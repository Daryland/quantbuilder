from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime


class BacktestConfig(BaseModel):
    strategy_id: str
    start_date: str = "2022-01-01"
    end_date: str = "2024-12-31"
    initial_capital: float = 100000
    parameters: dict = {}
    commission_per_share: float = 0.005
    slippage_bps: float = 5


class BacktestRunOut(BaseModel):
    id: str
    strategy_id: str
    config: dict
    status: str
    results: Optional[dict]
    equity_curve: Optional[list]
    trade_log: Optional[list]
    error_message: Optional[str]
    created_at: Optional[datetime]
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


class BacktestPromoteRequest(BaseModel):
    new_strategy_id: str
    new_strategy_name: str
