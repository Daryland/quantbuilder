from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class PositionOut(BaseModel):
    id: str
    ticker: str
    strategy_id: Optional[str]
    asset_class: str
    side: str
    quantity: float
    avg_entry: float
    current_price: Optional[float]
    unrealized_pnl: Optional[float]
    realized_pnl: Optional[float]
    stop_price: Optional[float]
    target_price: Optional[float]
    opened_at: Optional[datetime]
    status: str

    class Config:
        from_attributes = True


class PortfolioSummary(BaseModel):
    equity: float
    cash: float
    buying_power: float
    daily_pl: float
    daily_pl_pct: float
    portfolio_value: float
    open_positions_count: int
    pending_signals_count: int

    class Config:
        from_attributes = True


class RiskUtilization(BaseModel):
    daily_pl_pct: float
    daily_pl_limit_pct: float
    drawdown_pct: float
    drawdown_limit_pct: float
    total_positions: int
    max_positions: int
    equities_pct: float
    equities_limit_pct: float
    options_pct: float
    options_limit_pct: float
    crypto_pct: float
    crypto_limit_pct: float
    circuit_breaker_active: bool
    circuit_breaker_level: str
    circuit_breaker_message: str
