"""
Portfolio-level backtesting engine.
Uses the same AbstractStrategy implementations as the live trading engine.
"""
import logging
from datetime import datetime, timedelta, date
from typing import Optional
from sqlalchemy.orm import Session
from ..signal_engine.strategies import get_strategy
from ..signal_engine.regime import RegimeState
from ..data_ingestion.alpaca_data import get_bars_df, compute_indicators
from .metrics import compute_metrics

logger = logging.getLogger(__name__)


def run_backtest(config: dict, db: Session) -> dict:
    """
    Execute a full portfolio backtest.

    config keys:
      strategy_id, start_date, end_date, initial_capital,
      parameters, commission_per_share, slippage_bps,
      max_positions, risk_per_trade
    """
    strategy_id = config.get("strategy_id", "equity_trend_v1")
    start_date = datetime.strptime(config.get("start_date", "2022-01-01"), "%Y-%m-%d").date()
    end_date = datetime.strptime(config.get("end_date", "2024-12-31"), "%Y-%m-%d").date()
    initial_capital = float(config.get("initial_capital", 100000))
    parameters = config.get("parameters", {})
    commission_per_share = float(config.get("commission_per_share", 0.005))
    slippage_bps = float(config.get("slippage_bps", 5))

    try:
        strategy = get_strategy(strategy_id)
    except ValueError as e:
        return {"error": str(e)}

    # Load all required OHLCV data from DB
    from ...models.market_data import OHLCV
    from sqlalchemy import func

    tickers_query = db.query(OHLCV.ticker).distinct().all()
    universe = [row[0] for row in tickers_query if row[0] not in ("SPY",)]
    universe = universe[:50]  # limit for performance

    # Preload all bars into memory
    all_bars: dict[str, list[dict]] = {}
    for ticker in universe + ["SPY"]:
        bars = get_bars_df(db, ticker, "1Day", limit=2000)
        if bars:
            all_bars[ticker] = bars

    if not all_bars:
        return {"error": "No market data available. Run data sync first."}

    # Get all unique trading dates
    trading_dates = sorted(set(
        b["time"].date() if hasattr(b["time"], "date") else b["time"]
        for bars in all_bars.values()
        for b in bars
    ))
    trading_dates = [d for d in trading_dates if start_date <= d <= end_date]

    if not trading_dates:
        return {"error": f"No trading dates found between {start_date} and {end_date}"}

    # --- SIMULATION STATE ---
    cash = initial_capital
    hwm = initial_capital
    positions: dict[str, dict] = {}  # ticker → position dict
    equity_curve = []
    trade_log = []
    slippage_mult = 1 + (slippage_bps / 10000)

    def get_bar_on_date(ticker: str, dt: date) -> Optional[dict]:
        bars = all_bars.get(ticker, [])
        for b in bars:
            bd = b["time"].date() if hasattr(b["time"], "date") else b["time"]
            if bd == dt:
                return b
        return None

    def get_bars_up_to(ticker: str, dt: date) -> list[dict]:
        bars = all_bars.get(ticker, [])
        result = []
        for b in bars:
            bd = b["time"].date() if hasattr(b["time"], "date") else b["time"]
            if bd <= dt:
                result.append(b)
        return result

    def get_equity(dt: date) -> float:
        total = cash
        for ticker, pos in positions.items():
            bar = get_bar_on_date(ticker, dt)
            price = bar["close"] if bar else pos["avg_entry"]
            total += pos["quantity"] * price
        return total

    # Build a simple regime approximation using SPY data
    def approx_regime(dt: date) -> RegimeState:
        spy_bars = get_bars_up_to("SPY", dt)
        if len(spy_bars) >= 200:
            ind = compute_indicators(spy_bars[-252:])
            sma50_arr = ind.get("sma50", [])
            sma200_arr = ind.get("sma200", [])
            latest_sma50 = next((v for v in reversed(sma50_arr) if v is not None), None)
            latest_sma200 = next((v for v in reversed(sma200_arr) if v is not None), None)
            latest_close = spy_bars[-1]["close"]
            if latest_sma50 and latest_sma200:
                if latest_close > latest_sma50 > latest_sma200:
                    trend = "bull"
                elif latest_close < latest_sma50 < latest_sma200:
                    trend = "bear"
                else:
                    trend = "neutral"
            else:
                trend = "neutral"
        else:
            trend = "neutral"
        return RegimeState(trend=trend, volatility="normal", sentiment="neutral", fg_value=50.0)

    prev_equity = initial_capital

    for sim_date in trading_dates:
        # Update position prices
        for ticker in list(positions.keys()):
            bar = get_bar_on_date(ticker, sim_date)
            if bar:
                positions[ticker]["current_price"] = bar["close"]
                # Update highest price for trailing stop
                if bar["high"] > positions[ticker].get("highest_price", 0):
                    positions[ticker]["highest_price"] = bar["high"]

        # Check exits for existing positions
        for ticker in list(positions.keys()):
            pos = positions[ticker]
            bar = get_bar_on_date(ticker, sim_date)
            if not bar:
                continue

            regime = approx_regime(sim_date)
            exit_decision = strategy.should_exit(pos, bar, regime, parameters)

            if exit_decision.should_exit:
                exit_price = exit_decision.exit_price or bar["close"]
                exit_price *= slippage_mult  # slippage on exit (sells at lower)
                if pos["side"] == "long":
                    exit_price = exit_price / slippage_mult  # sell = lower price
                proceeds = exit_price * pos["quantity"]
                cost = pos["avg_entry"] * pos["quantity"]
                commission = pos["quantity"] * commission_per_share * 2
                pnl = proceeds - cost - commission
                r_multiple = pnl / (pos.get("risk_amount", 1)) if pos.get("risk_amount", 0) > 0 else 0
                opened_at = pos.get("opened_at")
                holding_days = (sim_date - opened_at).days if opened_at else 0

                cash += proceeds - commission
                trade_log.append({
                    "ticker": ticker,
                    "entry_price": pos["avg_entry"],
                    "exit_price": exit_price,
                    "quantity": pos["quantity"],
                    "pnl": round(pnl, 2),
                    "r_multiple": round(r_multiple, 2),
                    "holding_days": holding_days,
                    "exit_reason": exit_decision.reason,
                    "entry_date": str(opened_at),
                    "exit_date": str(sim_date),
                })
                del positions[ticker]

        # Circuit breaker: check daily loss
        current_equity = get_equity(sim_date)
        daily_pnl_pct = (current_equity - prev_equity) / prev_equity if prev_equity > 0 else 0
        drawdown = (hwm - current_equity) / hwm if hwm > 0 else 0

        if daily_pnl_pct < -0.02 or drawdown > 0.15:
            # Skip new entries
            equity_curve.append({"date": str(sim_date), "equity": round(current_equity, 2), "drawdown": round(drawdown, 4)})
            hwm = max(hwm, current_equity)
            prev_equity = current_equity
            continue

        # Generate new signals
        regime = approx_regime(sim_date)
        existing_tickers = list(positions.keys())
        bars_snapshot: dict[str, list[dict]] = {}
        for ticker in universe:
            bars = get_bars_up_to(ticker, sim_date)
            if bars:
                bars_snapshot[ticker] = bars

        signals = strategy.generate_signals(
            universe=universe,
            bars_by_ticker=bars_snapshot,
            regime=regime,
            account_equity=current_equity,
            existing_tickers=existing_tickers,
            parameters=parameters,
        )

        max_pos = parameters.get("max_positions", 10)
        for signal in signals:
            if len(positions) >= max_pos:
                break
            ticker = signal.ticker
            if ticker in positions:
                continue

            entry_price = signal.proposed_entry * slippage_mult
            quantity = signal.proposed_size or 1
            cost = entry_price * quantity + (quantity * commission_per_share)

            if cost > cash * 0.95:  # don't over-allocate
                continue

            cash -= cost
            positions[ticker] = {
                "ticker": ticker,
                "side": "long",
                "quantity": quantity,
                "avg_entry": entry_price,
                "current_price": entry_price,
                "stop_price": signal.proposed_stop,
                "target_price": signal.proposed_target,
                "highest_price": entry_price,
                "opened_at": sim_date,
                "risk_amount": (entry_price - signal.proposed_stop) * quantity if signal.proposed_stop else 0,
            }

        current_equity = get_equity(sim_date)
        hwm = max(hwm, current_equity)
        drawdown = (hwm - current_equity) / hwm if hwm > 0 else 0
        equity_curve.append({"date": str(sim_date), "equity": round(current_equity, 2), "drawdown": round(drawdown, 4)})
        prev_equity = current_equity

    results = compute_metrics(equity_curve, trade_log)
    return {
        "results": results,
        "equity_curve": equity_curve,
        "trade_log": trade_log,
    }
