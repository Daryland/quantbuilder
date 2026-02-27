from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime


class StrategyOut(BaseModel):
    id: str
    name: str
    description: Optional[str]
    asset_class: str
    style: str
    is_live: bool
    automation_on: bool
    parameters: dict
    regime_gates: Optional[dict]
    performance_cache: Optional[dict]
    parent_id: Optional[str]
    created_at: Optional[datetime]

    class Config:
        from_attributes = True


class StrategyCreate(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    asset_class: str = "equities"
    style: str = "trend_following"
    parameters: dict = {}
    regime_gates: dict = {}


class StrategyUpdate(BaseModel):
    parameters: Optional[dict] = None
    automation_on: Optional[bool] = None
    is_live: Optional[bool] = None
    name: Optional[str] = None
    description: Optional[str] = None


class StrategyParamsUpdate(BaseModel):
    parameters: dict


class AutomationToggle(BaseModel):
    automation_on: bool
