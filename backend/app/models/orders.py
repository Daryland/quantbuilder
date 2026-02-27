import uuid
from sqlalchemy import Column, String, Float, DateTime, JSON, ForeignKey, Boolean
from sqlalchemy.sql import func
from ..database import Base


def generate_uuid():
    return str(uuid.uuid4())


class Order(Base):
    __tablename__ = "orders"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    signal_id = Column(String(36), ForeignKey("signal_events.id"), nullable=True, index=True)
    strategy_id = Column(String(50), nullable=True, index=True)
    ticker = Column(String(10), nullable=False, index=True)
    asset_class = Column(String(20), nullable=False, default="equities")
    order_type = Column(String(20), nullable=False, default="market")  # market, limit, stop_limit
    side = Column(String(10), nullable=False)   # buy, sell
    quantity = Column(Float, nullable=False)
    limit_price = Column(Float, nullable=True)
    stop_price = Column(Float, nullable=True)
    broker_order_id = Column(String(100), nullable=True, unique=True, index=True)
    status = Column(String(20), nullable=False, default="pending", index=True)
    # statuses: pending, submitted, filled, partially_filled, cancelled, rejected, expired
    filled_price = Column(Float, nullable=True)
    filled_qty = Column(Float, nullable=True)
    commission = Column(Float, nullable=True, default=0.0)
    slippage = Column(Float, nullable=True)
    is_manual = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    submitted_at = Column(DateTime(timezone=True), nullable=True)
    filled_at = Column(DateTime(timezone=True), nullable=True)
    raw_broker_response = Column(JSON, nullable=True)

    def __repr__(self):
        return f"<Order {self.ticker} {self.side} {self.quantity} {self.status}>"


class Position(Base):
    __tablename__ = "positions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    ticker = Column(String(10), nullable=False, index=True)
    strategy_id = Column(String(50), nullable=True, index=True)
    asset_class = Column(String(20), nullable=False, default="equities")
    side = Column(String(10), nullable=False)          # long, short
    quantity = Column(Float, nullable=False)
    avg_entry = Column(Float, nullable=False)
    current_price = Column(Float, nullable=True)
    unrealized_pnl = Column(Float, nullable=True, default=0.0)
    realized_pnl = Column(Float, nullable=True, default=0.0)
    stop_price = Column(Float, nullable=True)
    target_price = Column(Float, nullable=True)
    trailing_stop_pct = Column(Float, nullable=True)   # e.g., 0.20 = 20% trail
    highest_price = Column(Float, nullable=True)       # for trailing stop tracking
    opened_at = Column(DateTime(timezone=True), server_default=func.now())
    closed_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(10), nullable=False, default="open", index=True)  # open, closed
    close_reason = Column(String(30), nullable=True)   # stop_hit, target_hit, time_stop, manual

    def __repr__(self):
        return f"<Position {self.ticker} {self.side} {self.quantity} @ {self.avg_entry}>"
