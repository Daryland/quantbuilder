from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class OrderOut(BaseModel):
    id: str
    signal_id: Optional[str]
    strategy_id: Optional[str]
    ticker: str
    asset_class: str
    order_type: str
    side: str
    quantity: float
    limit_price: Optional[float]
    stop_price: Optional[float]
    broker_order_id: Optional[str]
    status: str
    filled_price: Optional[float]
    filled_qty: Optional[float]
    commission: Optional[float]
    is_manual: bool
    created_at: Optional[datetime]
    filled_at: Optional[datetime]

    class Config:
        from_attributes = True


class ManualOrderRequest(BaseModel):
    ticker: str
    side: str                  # "buy" or "sell"
    quantity: float
    order_type: str = "market"
    limit_price: Optional[float] = None
    stop_price: Optional[float] = None
    target_price: Optional[float] = None
    strategy_id: Optional[str] = None
