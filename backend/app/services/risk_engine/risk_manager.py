from dataclasses import dataclass
from typing import Optional
from sqlalchemy.orm import Session
import logging

logger = logging.getLogger(__name__)


@dataclass
class CircuitBreakerResult:
    triggered: bool
    level: str = ""          # DAILY_LOSS, MAX_DRAWDOWN, SOFT_DRAWDOWN, VOL_CRISIS, FOMC_DAY, OK
    action: str = ""         # pause_new_trades, pause_all, reduce_size_50pct, require_human_confirm
    message: str = ""
    size_multiplier: float = 1.0


@dataclass
class OrderCheckResult:
    approved: bool
    reason: str = ""
    adjusted_size: Optional[float] = None


def check_circuit_breakers(
    daily_pnl_pct: float,
    drawdown_pct: float,
    regime,
    risk_config,
) -> CircuitBreakerResult:
    """
    Check all circuit breakers. Returns the most severe triggered breaker.
    """
    # 1. Crisis volatility — hardest block
    if regime and regime.volatility == "crisis":
        return CircuitBreakerResult(
            triggered=True,
            level="VOL_CRISIS",
            action="require_human_confirm",
            message="Market volatility in crisis regime. Human confirmation required.",
            size_multiplier=0.0,
        )

    # 2. Max drawdown — full pause
    if drawdown_pct > risk_config.max_drawdown_pct:
        return CircuitBreakerResult(
            triggered=True,
            level="MAX_DRAWDOWN",
            action="pause_all",
            message=f"Max drawdown breached: {drawdown_pct:.1%} > {risk_config.max_drawdown_pct:.1%}",
            size_multiplier=0.0,
        )

    # 3. Soft drawdown — reduce size
    if drawdown_pct > risk_config.max_drawdown_reduce_pct:
        return CircuitBreakerResult(
            triggered=True,
            level="SOFT_DRAWDOWN",
            action="reduce_size_50pct",
            message=f"Soft drawdown threshold hit: {drawdown_pct:.1%}. Reducing size 50%.",
            size_multiplier=0.50,
        )

    # 4. Daily loss — pause new trades for today
    if daily_pnl_pct < -risk_config.max_daily_loss_pct:
        return CircuitBreakerResult(
            triggered=True,
            level="DAILY_LOSS",
            action="pause_new_trades",
            message=f"Daily loss limit: {daily_pnl_pct:.1%}. No new trades today.",
            size_multiplier=0.0,
        )

    return CircuitBreakerResult(triggered=False, level="OK", action="", size_multiplier=1.0)


def check_order_limits(
    ticker: str,
    side: str,
    proposed_size: float,
    proposed_entry: float,
    asset_class: str,
    current_positions: list,
    account_equity: float,
    risk_config,
) -> OrderCheckResult:
    """
    Validate a proposed order against all portfolio-level constraints.
    """
    if account_equity <= 0:
        return OrderCheckResult(approved=False, reason="Account equity is zero or unknown")

    # 1. Max total positions
    open_positions = [p for p in current_positions if p.get("status") == "open"]
    if len(open_positions) >= risk_config.max_total_positions:
        return OrderCheckResult(
            approved=False,
            reason=f"Max positions reached ({risk_config.max_total_positions})"
        )

    # 2. Duplicate position check
    tickers_held = [p.get("ticker") for p in open_positions]
    if ticker in tickers_held and side == "buy":
        return OrderCheckResult(approved=False, reason=f"Already holding {ticker}")

    # 3. Position size cap
    position_value = proposed_size * proposed_entry
    position_pct = position_value / account_equity
    if position_pct > risk_config.max_single_position_pct:
        # Adjust down to max allowed
        max_value = account_equity * risk_config.max_single_position_pct
        adjusted_size = max_value / proposed_entry if proposed_entry > 0 else proposed_size
        return OrderCheckResult(
            approved=True,
            reason=f"Size capped at {risk_config.max_single_position_pct:.0%} of equity",
            adjusted_size=round(adjusted_size, 0),
        )

    # 4. Asset class cap
    class_value = sum(
        p.get("quantity", 0) * p.get("current_price", p.get("avg_entry", 0))
        for p in open_positions
        if p.get("asset_class") == asset_class
    )
    class_pct = class_value / account_equity
    cap_map = {
        "equities": risk_config.max_equities_pct,
        "options": risk_config.max_options_pct,
        "crypto": risk_config.max_crypto_pct,
    }
    cap = cap_map.get(asset_class, 0.65)
    if class_pct + (position_value / account_equity) > cap:
        return OrderCheckResult(
            approved=False,
            reason=f"{asset_class} allocation cap ({cap:.0%}) would be exceeded"
        )

    return OrderCheckResult(approved=True, reason="All checks passed")
