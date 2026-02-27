from datetime import datetime, timedelta, timezone
from .base import AbstractStrategy, SignalOutput, ExitDecision
from ...data_ingestion.alpaca_data import compute_indicators
import logging

logger = logging.getLogger(__name__)

DEFAULT_PARAMS = {
    "risk_per_trade": 0.005,        # 0.5% of equity per trade
    "max_positions": 10,
    "min_rs_rank": 0,               # no RS filter in Phase 1 (no Finviz yet)
    "holding_period_max": 20,       # trading days
    "stop_pct": 0.07,               # 7% hard stop
    "stop_atr_mult": 1.5,           # 1.5x ATR stop (takes whichever is tighter)
    "trailing_stop_activate_pct": 0.10,  # activate trail after +10%
    "trailing_stop_pct": 0.20,      # trail 20% below peak
    "target_pct": 0.20,             # 20% take-profit target
    "volume_mult_min": 1.5,         # volume must be 1.5x 20-day avg on entry
    "min_price": 5.0,               # filter penny stocks
    "max_price": 2000.0,
    "signal_threshold": 0.0,        # min signal strength (0.0-1.0)
}


class EquityTrendStrategy(AbstractStrategy):

    @property
    def strategy_id(self) -> str:
        return "equity_trend_v1"

    @property
    def asset_class(self) -> str:
        return "equities"

    @property
    def style(self) -> str:
        return "trend_following"

    def get_default_parameters(self) -> dict:
        return DEFAULT_PARAMS.copy()

    def generate_signals(
        self,
        universe: list[str],
        bars_by_ticker: dict[str, list[dict]],
        regime,
        account_equity: float,
        existing_tickers: list[str],
        parameters: dict,
    ) -> list[SignalOutput]:

        p = {**DEFAULT_PARAMS, **parameters}
        signals = []

        # Regime gate
        if regime.trend == "bear" and regime.volatility in ["elevated", "crisis"]:
            logger.info("equity_trend_v1: blocked by regime (bear + elevated vol)")
            return []

        if regime.volatility == "crisis":
            return []

        for ticker in universe:
            if ticker in existing_tickers:
                continue

            bars = bars_by_ticker.get(ticker, [])
            if len(bars) < 210:  # need 200+ for SMA200
                continue

            signal = self._evaluate_entry(ticker, bars, regime, account_equity, p)
            if signal:
                signals.append(signal)

        # Sort by signal strength, return top N (cap at max_positions)
        signals.sort(key=lambda s: s.signal_strength, reverse=True)
        return signals[:p["max_positions"]]

    def _evaluate_entry(self, ticker, bars, regime, account_equity, p) -> SignalOutput | None:
        indicators = compute_indicators(bars)
        if not indicators:
            return None

        closes = [b["close"] for b in bars]
        volumes = [b["volume"] for b in bars]
        current_close = closes[-1]
        current_volume = volumes[-1]

        if current_close < p["min_price"] or current_close > p["max_price"]:
            return None

        sma20 = indicators.get("sma20", [])
        sma50 = indicators.get("sma50", [])
        sma200 = indicators.get("sma200", [])
        rsi14 = indicators.get("rsi14", [])
        atr14 = indicators.get("atr14", [])
        avg_vol = indicators.get("avg_vol_20", [])

        # Get latest non-None values
        def latest(arr):
            for v in reversed(arr):
                if v is not None:
                    return v
            return None

        latest_sma20 = latest(sma20)
        latest_sma50 = latest(sma50)
        latest_sma200 = latest(sma200)
        latest_rsi = latest(rsi14)
        latest_atr = latest(atr14)
        latest_avg_vol = latest(avg_vol)
        prev_rsi = next((v for v in reversed(rsi14[:-1]) if v is not None), None)

        if not all([latest_sma50, latest_sma200, latest_rsi, latest_atr, latest_avg_vol]):
            return None

        # --- ENTRY CONDITIONS ---
        # 1. Trend alignment: price > SMA50 > SMA200 (golden cross structure)
        trend_aligned = current_close > latest_sma50 > latest_sma200
        if not trend_aligned:
            return None

        # 2. RSI momentum: RSI 45-70 (not overbought, has room to run)
        rsi_ok = 45 <= latest_rsi <= 70
        if not rsi_ok:
            return None

        # 3. RSI momentum: recently crossed above 50 or consolidating above
        rsi_positive = latest_rsi > 50

        # 4. Volume confirmation: current volume > 1.5x 20-day avg
        volume_ok = current_volume >= latest_avg_vol * p["volume_mult_min"]

        # --- SIGNAL STRENGTH (0-1 composite) ---
        strength = 0.0
        # Trend alignment  (0.3 weight)
        margin_pct = (latest_sma50 - latest_sma200) / latest_sma200
        strength += min(margin_pct / 0.05, 1.0) * 0.30

        # RSI quality (0.2 weight) — sweet spot 55-65
        rsi_score = 1.0 - abs(latest_rsi - 60) / 20
        strength += max(rsi_score, 0) * 0.20

        # Volume (0.25 weight)
        vol_ratio = current_volume / latest_avg_vol if latest_avg_vol > 0 else 1.0
        strength += min(vol_ratio / 3.0, 1.0) * 0.25

        # Price above SMA20 (0.15 weight)
        if latest_sma20 and current_close > latest_sma20:
            strength += 0.15

        # Not near 52-week high resistance (0.10 weight)
        high_52w = max(b["high"] for b in bars[-252:]) if len(bars) >= 252 else max(b["high"] for b in bars)
        dist_from_high = (high_52w - current_close) / high_52w
        if dist_from_high > 0.10:
            strength += 0.10

        strength = round(min(strength, 1.0), 3)

        if strength < p["signal_threshold"]:
            return None

        if not volume_ok:
            strength *= 0.7  # penalize but don't eliminate

        # --- POSITION SIZING ---
        atr_stop = current_close - (p["stop_atr_mult"] * latest_atr)
        pct_stop = current_close * (1 - p["stop_pct"])
        stop_price = max(atr_stop, pct_stop)  # tighter stop wins

        risk_per_share = current_close - stop_price
        if risk_per_share <= 0:
            return None

        risk_amount = account_equity * p["risk_per_trade"] * regime.size_multiplier
        raw_size = risk_amount / risk_per_share
        size = round(raw_size, 0)
        if size < 1:
            return None

        target_price = round(current_close * (1 + p["target_pct"]), 2)
        expires_at = datetime.now(timezone.utc) + timedelta(days=2)

        rationale = {
            "trend_aligned": trend_aligned,
            "rsi": round(latest_rsi, 1),
            "volume_ratio": round(vol_ratio, 2),
            "sma50": round(latest_sma50, 2),
            "sma200": round(latest_sma200, 2),
            "atr": round(latest_atr, 2),
            "regime_trend": regime.trend,
            "regime_sentiment": regime.sentiment,
            "size_multiplier": regime.size_multiplier,
        }

        return SignalOutput(
            strategy_id=self.strategy_id,
            ticker=ticker,
            asset_class=self.asset_class,
            direction=1,
            signal_strength=strength,
            proposed_entry=round(current_close, 2),
            proposed_stop=round(stop_price, 2),
            proposed_target=target_price,
            proposed_size=size,
            rationale=rationale,
            regime_snapshot=regime.to_dict(),
            expires_at=expires_at,
        )

    def should_exit(self, position: dict, current_bar: dict, regime, parameters: dict) -> ExitDecision:
        p = {**DEFAULT_PARAMS, **parameters}

        entry = position.get("avg_entry", 0)
        stop = position.get("stop_price")
        target = position.get("target_price")
        highest = position.get("highest_price", entry)
        opened_at = position.get("opened_at")
        side = position.get("side", "long")

        low = current_bar.get("low", 0)
        high = current_bar.get("high", 0)
        close = current_bar.get("close", 0)

        if side == "long":
            # Hard stop hit (using intraday low)
            if stop and low <= stop:
                return ExitDecision(should_exit=True, reason="stop_hit", exit_price=stop)

            # Target hit
            if target and high >= target:
                return ExitDecision(should_exit=True, reason="target_hit", exit_price=target)

            # Trailing stop: activate after +activate_pct gain
            if highest and entry > 0:
                gain_pct = (highest - entry) / entry
                if gain_pct >= p["trailing_stop_activate_pct"]:
                    trail_stop = highest * (1 - p["trailing_stop_pct"])
                    if close <= trail_stop:
                        return ExitDecision(should_exit=True, reason="trailing_stop", exit_price=close)

            # Time stop
            if opened_at:
                if isinstance(opened_at, str):
                    opened_at = datetime.fromisoformat(opened_at)
                days_held = (datetime.now(timezone.utc) - opened_at.replace(tzinfo=timezone.utc)).days
                if days_held >= p["holding_period_max"]:
                    return ExitDecision(should_exit=True, reason="time_stop", exit_price=close)

        return ExitDecision(should_exit=False)
