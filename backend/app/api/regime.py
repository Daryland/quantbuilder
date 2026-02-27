from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from ..database import get_db
from ..services.signal_engine.regime import get_latest_regime, compute_regime

router = APIRouter(prefix="/regime", tags=["regime"])


@router.get("/current")
def get_current_regime(db: Session = Depends(get_db)):
    regime = get_latest_regime(db)
    return regime.to_dict()


@router.post("/refresh")
def refresh_regime(background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Manually trigger a regime recalculation."""
    background_tasks.add_task(_refresh_regime_task)
    return {"message": "Regime refresh triggered"}


def _refresh_regime_task():
    from ..database import SessionLocal
    from ..services.data_ingestion.fear_greed import sync_fear_greed
    from ..services.signal_engine.regime import compute_regime
    db = SessionLocal()
    try:
        sync_fear_greed(db)
        compute_regime(db)
    finally:
        db.close()
