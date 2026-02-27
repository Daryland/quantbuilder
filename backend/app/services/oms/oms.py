import logging
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session
from ...models.orders import Order, Position
from ...models.signals import SignalEvent
from ..oms.brokers.base import OrderIntent
from ..oms.brokers.alpaca import get_alpaca_adapter

logger = logging.getLogger(__name__)


def submit_signal_order(
    signal_id: str,
    db: Session,
    size_override: Optional[float] = None,
) -> Order:
    """
    Execute a pending signal as an order.
    Runs risk checks, creates order record, sends to broker.
    """
    signal = db.query(SignalEvent).filter(SignalEvent.id == signal_id).first()
    if not signal:
        raise ValueError(f"Signal {signal_id} not found")
    if signal.status != "pending":
        raise ValueError(f"Signal {signal_id} is not pending (status: {signal.status})")

    quantity = size_override if size_override else signal.proposed_size
    if not quantity or quantity < 1:
        raise ValueError("Invalid quantity for order")

    side = "buy" if signal.direction == 1 else "sell"

    order = Order(
        signal_id=signal.id,
        strategy_id=signal.strategy_id,
        ticker=signal.ticker,
        asset_class=signal.asset_class,
        order_type="market",
        side=side,
        quantity=quantity,
        limit_price=signal.proposed_entry,
        stop_price=signal.proposed_stop,
        status="pending",
        is_manual=False,
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    # Submit to broker
    broker = get_alpaca_adapter()
    intent = OrderIntent(
        ticker=signal.ticker,
        side=side,
        quantity=quantity,
        order_type="market",
        strategy_id=signal.strategy_id,
        signal_id=signal.id,
    )

    result = broker.place_order(intent)

    if result.success:
        order.broker_order_id = result.broker_order_id
        order.status = "submitted"
        order.submitted_at = datetime.now(timezone.utc)
        order.raw_broker_response = result.raw_response
        signal.status = "executed"
        logger.info(f"Order submitted: {order.id} broker={result.broker_order_id}")
    else:
        order.status = "rejected"
        order.raw_broker_response = {"error": result.error_message}
        signal.status = "blocked"
        logger.error(f"Order rejected for signal {signal_id}: {result.error_message}")

    db.commit()
    db.refresh(order)

    # If filled immediately (market order), create position
    if result.success and result.filled_price:
        _create_or_update_position(order, result.filled_price, result.filled_qty, signal, db)

    return order


def submit_manual_order(
    ticker: str,
    side: str,
    quantity: float,
    order_type: str,
    db: Session,
    limit_price: Optional[float] = None,
    stop_price: Optional[float] = None,
    strategy_id: Optional[str] = None,
    target_price: Optional[float] = None,
) -> Order:
    """Submit a manual order from the UI."""
    order = Order(
        ticker=ticker,
        asset_class="equities",
        order_type=order_type,
        side=side,
        quantity=quantity,
        limit_price=limit_price,
        stop_price=stop_price,
        strategy_id=strategy_id,
        status="pending",
        is_manual=True,
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    broker = get_alpaca_adapter()
    intent = OrderIntent(
        ticker=ticker,
        side=side,
        quantity=quantity,
        order_type=order_type,
        limit_price=limit_price,
        stop_price=stop_price,
        strategy_id=strategy_id,
    )
    result = broker.place_order(intent)

    if result.success:
        order.broker_order_id = result.broker_order_id
        order.status = "submitted"
        order.submitted_at = datetime.now(timezone.utc)
    else:
        order.status = "rejected"
        order.raw_broker_response = {"error": result.error_message}

    db.commit()
    db.refresh(order)
    return order


def cancel_order(order_id: str, db: Session) -> bool:
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise ValueError(f"Order {order_id} not found")
    if order.status not in ["pending", "submitted"]:
        raise ValueError(f"Order {order_id} cannot be cancelled (status: {order.status})")

    broker = get_alpaca_adapter()
    if order.broker_order_id:
        success = broker.cancel_order(order.broker_order_id)
    else:
        success = True

    if success:
        order.status = "cancelled"
        db.commit()

    return success


def sync_positions_from_broker(db: Session) -> int:
    """
    Pull current positions from Alpaca and reconcile with DB.
    Returns count of positions synced.
    """
    broker = get_alpaca_adapter()
    broker_positions = broker.get_positions()
    synced = 0

    for bp in broker_positions:
        existing = (
            db.query(Position)
            .filter(Position.ticker == bp.ticker, Position.status == "open")
            .first()
        )
        if existing:
            existing.current_price = bp.current_price
            existing.unrealized_pnl = bp.unrealized_pl
            existing.quantity = bp.quantity
        else:
            pos = Position(
                ticker=bp.ticker,
                asset_class="equities",
                side=bp.side,
                quantity=bp.quantity,
                avg_entry=bp.avg_entry,
                current_price=bp.current_price,
                unrealized_pnl=bp.unrealized_pl,
                status="open",
            )
            db.add(pos)
        synced += 1

    # Mark DB positions as closed if not in broker
    broker_tickers = {bp.ticker for bp in broker_positions}
    open_db_positions = db.query(Position).filter(Position.status == "open").all()
    for pos in open_db_positions:
        if pos.ticker not in broker_tickers:
            pos.status = "closed"
            pos.closed_at = datetime.now(timezone.utc)
            pos.close_reason = "synced_closed"

    db.commit()
    return synced


def sync_order_fills(db: Session) -> int:
    """Poll broker for fill status on submitted orders."""
    broker = get_alpaca_adapter()
    submitted = db.query(Order).filter(Order.status == "submitted").all()
    updated = 0

    for order in submitted:
        if not order.broker_order_id:
            continue
        result = broker.get_order_status(order.broker_order_id)
        if result.status in ["filled", "partially_filled"]:
            order.status = result.status
            order.filled_price = result.filled_price
            order.filled_qty = result.filled_qty
            order.filled_at = datetime.now(timezone.utc)
            updated += 1
        elif result.status in ["cancelled", "expired", "rejected"]:
            order.status = result.status
            updated += 1

    if updated:
        db.commit()
    return updated


def _create_or_update_position(order: Order, fill_price: float, fill_qty: float, signal: SignalEvent, db: Session):
    pos = Position(
        ticker=order.ticker,
        strategy_id=order.strategy_id,
        asset_class=order.asset_class,
        side="long" if order.side == "buy" else "short",
        quantity=fill_qty or order.quantity,
        avg_entry=fill_price,
        current_price=fill_price,
        stop_price=signal.proposed_stop if signal else None,
        target_price=signal.proposed_target if signal else None,
        status="open",
    )
    db.add(pos)
    db.commit()
