from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class SignalOut(BaseModel):
    id: str
    created_at: Optional[datetime]
    strategy_id: str
    ticker: str
    asset_class: str
    direction: int
    signal_strength: Optional[float]
    proposed_size: Optional[float]
    proposed_entry: Optional[float]
    proposed_stop: Optional[float]
    proposed_target: Optional[float]
    rationale: Optional[dict]
    regime_snapshot: Optional[dict]
    status: str
    expires_at: Optional[datetime]

    class Config:
        from_attributes = True


class SignalExecuteRequest(BaseModel):
    size_override: Optional[float] = None


class SignalSkipRequest(BaseModel):
    notes: Optional[str] = None
