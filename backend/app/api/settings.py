from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from ..database import get_db
from ..models.alt_data import RiskConfig
from ..services.oms.brokers.alpaca import get_alpaca_adapter

router = APIRouter(prefix="/settings", tags=["settings"])


class RiskConfigOut(BaseModel):
    max_daily_loss_pct: float
    max_drawdown_pct: float
    max_drawdown_reduce_pct: float
    max_total_positions: int
    max_single_position_pct: float
    max_sector_concentration_pct: float
    max_equities_pct: float
    max_options_pct: float
    max_crypto_pct: float
    default_risk_per_trade_pct: float
    max_risk_per_trade_pct: float
    circuit_breaker_enabled: bool
    circuit_breaker_action: str
    auto_execute_window_sec: int
    training_mode: bool
    training_mode_size_pct: float
    global_automation_on: bool

    class Config:
        from_attributes = True


class RiskConfigUpdate(BaseModel):
    max_daily_loss_pct: Optional[float] = None
    max_drawdown_pct: Optional[float] = None
    max_drawdown_reduce_pct: Optional[float] = None
    max_total_positions: Optional[int] = None
    max_single_position_pct: Optional[float] = None
    max_equities_pct: Optional[float] = None
    max_options_pct: Optional[float] = None
    max_crypto_pct: Optional[float] = None
    default_risk_per_trade_pct: Optional[float] = None
    circuit_breaker_enabled: Optional[bool] = None
    circuit_breaker_action: Optional[str] = None
    auto_execute_window_sec: Optional[int] = None
    training_mode: Optional[bool] = None
    global_automation_on: Optional[bool] = None


def _get_or_create_risk_config(db: Session) -> RiskConfig:
    config = db.query(RiskConfig).filter(RiskConfig.id == 1).first()
    if not config:
        config = RiskConfig(id=1)
        db.add(config)
        db.commit()
        db.refresh(config)
    return config


@router.get("/risk", response_model=RiskConfigOut)
def get_risk_config(db: Session = Depends(get_db)):
    return _get_or_create_risk_config(db)


@router.put("/risk")
def update_risk_config(payload: RiskConfigUpdate, db: Session = Depends(get_db)):
    config = _get_or_create_risk_config(db)
    update_data = payload.model_dump(exclude_none=True)
    for key, value in update_data.items():
        setattr(config, key, value)
    db.commit()
    db.refresh(config)
    return {"message": "Risk configuration updated", "updated_fields": list(update_data.keys())}


@router.get("/connections")
def get_connections():
    broker = get_alpaca_adapter()
    alpaca_connected = broker.test_connection()
    return {
        "alpaca": {
            "connected": alpaca_connected,
            "paper_mode": broker.paper,
            "base_url": broker.base_url,
        },
        "crypto": {"connected": False, "note": "Phase 2"},
    }


@router.post("/connections/alpaca/test")
def test_alpaca_connection():
    broker = get_alpaca_adapter()
    connected = broker.test_connection()
    if connected:
        account = broker.get_account()
        return {
            "connected": True,
            "equity": account.equity,
            "paper_mode": broker.paper,
        }
    return {"connected": False, "error": "Could not connect to Alpaca API"}


@router.post("/data/sync")
def trigger_data_sync(background_tasks, db: Session = Depends(get_db)):
    from fastapi import BackgroundTasks
    from ..scheduler import _job_sync_market_data
    background_tasks.add_task(_job_sync_market_data)
    return {"message": "Data sync triggered in background"}
