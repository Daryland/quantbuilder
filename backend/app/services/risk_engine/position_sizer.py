from typing import Optional
import logging

logger = logging.getLogger(__name__)


def compute_atr_size(
    account_equity: float,
    risk_per_trade_pct: float,
    entry_price: float,
    stop_price: float,
    regime_size_multiplier: float = 1.0,
    max_position_pct: float = 0.05,
    training_mode: bool = False,
    training_size_pct: float = 0.10,
) -> float:
    """
    ATR/risk-based position sizing.
    Size = (equity * risk_pct * regime_mult) / (entry - stop)
    Capped at max_position_pct of equity.
    """
    if entry_price <= 0 or stop_price <= 0 or entry_price <= stop_price:
        return 0.0

    effective_risk_pct = risk_per_trade_pct * regime_size_multiplier
    if training_mode:
        effective_risk_pct *= training_size_pct

    risk_amount = account_equity * effective_risk_pct
    risk_per_share = entry_price - stop_price

    if risk_per_share <= 0:
        return 0.0

    raw_size = risk_amount / risk_per_share

    # Cap to max position size
    max_value = account_equity * max_position_pct
    max_shares = max_value / entry_price
    size = min(raw_size, max_shares)

    return round(max(size, 0), 0)


def compute_fixed_pct_size(
    account_equity: float,
    position_pct: float,
    entry_price: float,
    training_mode: bool = False,
    training_size_pct: float = 0.10,
) -> float:
    """Simple fixed-percentage sizing."""
    pct = position_pct * (training_size_pct if training_mode else 1.0)
    value = account_equity * pct
    return round(value / entry_price, 0) if entry_price > 0 else 0.0
