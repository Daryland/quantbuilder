from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from ..database import get_db
from ..models.signals import SignalEvent
from ..schemas.signal import SignalOut, SignalExecuteRequest, SignalSkipRequest
from ..services.oms.oms import submit_signal_order

router = APIRouter(prefix="/signals", tags=["signals"])


@router.get("/pending", response_model=list[SignalOut])
def get_pending_signals(db: Session = Depends(get_db)):
    signals = (
        db.query(SignalEvent)
        .filter(SignalEvent.status == "pending")
        .order_by(SignalEvent.created_at.desc())
        .limit(50)
        .all()
    )
    return signals


@router.get("/history", response_model=list[SignalOut])
def get_signal_history(
    strategy_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(SignalEvent)
    if strategy_id:
        query = query.filter(SignalEvent.strategy_id == strategy_id)
    if status:
        query = query.filter(SignalEvent.status == status)
    return query.order_by(SignalEvent.created_at.desc()).limit(limit).all()


@router.post("/{signal_id}/execute")
def execute_signal(
    signal_id: str,
    request: SignalExecuteRequest,
    db: Session = Depends(get_db),
):
    try:
        order = submit_signal_order(signal_id, db, size_override=request.size_override)
        return {"message": "Order submitted", "order_id": order.id, "status": order.status}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{signal_id}/skip")
def skip_signal(
    signal_id: str,
    request: SignalSkipRequest,
    db: Session = Depends(get_db),
):
    signal = db.query(SignalEvent).filter(SignalEvent.id == signal_id).first()
    if not signal:
        raise HTTPException(status_code=404, detail="Signal not found")
    if signal.status != "pending":
        raise HTTPException(status_code=400, detail=f"Signal status is {signal.status}")
    signal.status = "skipped"
    signal.notes = request.notes
    db.commit()
    return {"message": "Signal skipped"}
