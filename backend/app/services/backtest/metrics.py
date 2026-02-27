import math
from typing import Optional


def compute_metrics(equity_curve: list[dict], trade_log: list[dict]) -> dict:
    """
    Compute all performance metrics from equity curve and trade log.
    equity_curve: [{date, equity, drawdown}, ...]
    trade_log: [{pnl, r_multiple, holding_days, ...}, ...]
    """
    if not equity_curve or len(equity_curve) < 2:
        return {"error": "Insufficient data"}

    equities = [e["equity"] for e in equity_curve]
    start_equity = equities[0]
    end_equity = equities[-1]
    n_days = len(equities)

    # Returns
    returns = []
    for i in range(1, len(equities)):
        if equities[i - 1] > 0:
            returns.append((equities[i] - equities[i - 1]) / equities[i - 1])

    # CAGR
    years = n_days / 252
    if years > 0 and start_equity > 0:
        cagr = (end_equity / start_equity) ** (1 / years) - 1
    else:
        cagr = 0.0

    # Max drawdown
    drawdowns = [e.get("drawdown", 0) for e in equity_curve]
    max_drawdown = min(drawdowns) if drawdowns else 0.0

    # Sharpe (annualized, risk-free = 0 for simplicity)
    if returns:
        avg_return = sum(returns) / len(returns)
        std_return = _std(returns)
        sharpe = (avg_return / std_return * math.sqrt(252)) if std_return > 0 else 0.0
    else:
        avg_return = std_return = sharpe = 0.0

    # Sortino (downside deviation only)
    neg_returns = [r for r in returns if r < 0]
    if neg_returns:
        downside_std = _std(neg_returns)
        sortino = (avg_return / downside_std * math.sqrt(252)) if downside_std > 0 else 0.0
    else:
        sortino = sharpe  # no losing days

    # Calmar
    calmar = (cagr / abs(max_drawdown)) if max_drawdown != 0 else 0.0

    # Trade-level metrics
    if trade_log:
        pnls = [t.get("pnl", 0) for t in trade_log]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p <= 0]
        win_rate = len(wins) / len(pnls) if pnls else 0.0
        avg_win = sum(wins) / len(wins) if wins else 0.0
        avg_loss = sum(losses) / len(losses) if losses else 0.0
        profit_factor = abs(sum(wins) / sum(losses)) if losses and sum(losses) != 0 else 0.0

        r_multiples = [t.get("r_multiple", 0) for t in trade_log if t.get("r_multiple") is not None]
        avg_r = sum(r_multiples) / len(r_multiples) if r_multiples else 0.0

        holding_days = [t.get("holding_days", 0) for t in trade_log if t.get("holding_days") is not None]
        avg_holding = sum(holding_days) / len(holding_days) if holding_days else 0.0

        # Tail ratio (95th / abs(5th) percentile of returns)
        if len(returns) >= 20:
            sorted_returns = sorted(returns)
            p5 = sorted_returns[int(len(sorted_returns) * 0.05)]
            p95 = sorted_returns[int(len(sorted_returns) * 0.95)]
            tail_ratio = abs(p95 / p5) if p5 != 0 else 0.0
        else:
            tail_ratio = 0.0
    else:
        win_rate = avg_win = avg_loss = profit_factor = avg_r = avg_holding = tail_ratio = 0.0

    return {
        "cagr": round(cagr * 100, 2),
        "total_return_pct": round((end_equity - start_equity) / start_equity * 100, 2),
        "max_drawdown_pct": round(max_drawdown * 100, 2),
        "sharpe": round(sharpe, 3),
        "sortino": round(sortino, 3),
        "calmar": round(calmar, 3),
        "win_rate_pct": round(win_rate * 100, 1),
        "avg_win": round(avg_win, 2),
        "avg_loss": round(avg_loss, 2),
        "profit_factor": round(profit_factor, 3),
        "avg_r_multiple": round(avg_r, 3),
        "avg_holding_days": round(avg_holding, 1),
        "tail_ratio": round(tail_ratio, 3),
        "total_trades": len(trade_log) if trade_log else 0,
        "start_equity": round(start_equity, 2),
        "end_equity": round(end_equity, 2),
        "n_trading_days": n_days,
    }


def _std(data: list[float]) -> float:
    if len(data) < 2:
        return 0.0
    mean = sum(data) / len(data)
    variance = sum((x - mean) ** 2 for x in data) / (len(data) - 1)
    return math.sqrt(variance)
