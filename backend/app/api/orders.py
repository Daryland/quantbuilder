from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from ..database import get_db
from ..models.orders import Order
from ..schemas.order import OrderOut, ManualOrderRequest
from ..services.oms.oms import submit_manual_order, cancel_order

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("", response_model=list[OrderOut])
def get_orders(
    status: Optional[str] = Query(None),
    strategy_id: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(Order)
    if status:
        query = query.filter(Order.status == status)
    if strategy_id:
        query = query.filter(Order.strategy_id == strategy_id)
    return query.order_by(Order.created_at.desc()).limit(limit).all()


@router.post("", response_model=OrderOut)
def place_manual_order(payload: ManualOrderRequest, db: Session = Depends(get_db)):
    try:
        order = submit_manual_order(
            ticker=payload.ticker,
            side=payload.side,
            quantity=payload.quantity,
            order_type=payload.order_type,
            db=db,
            limit_price=payload.limit_price,
            stop_price=payload.stop_price,
            strategy_id=payload.strategy_id,
            target_price=payload.target_price,
        )
        return order
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{order_id}")
def cancel_order_endpoint(order_id: str, db: Session = Depends(get_db)):
    try:
        success = cancel_order(order_id, db)
        return {"message": "Order cancelled" if success else "Cancel failed", "order_id": order_id}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
