import uuid
from sqlalchemy import Column, String, Float, SmallInteger, DateTime, JSON, Text
from sqlalchemy.sql import func
from ..database import Base


def generate_uuid():
    return str(uuid.uuid4())


class SignalEvent(Base):
    __tablename__ = "signal_events"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    strategy_id = Column(String(50), nullable=False, index=True)
    ticker = Column(String(10), nullable=False, index=True)
    asset_class = Column(String(20), nullable=False, default="equities")
    direction = Column(SmallInteger, nullable=False)  # 1 = long, -1 = short
    signal_strength = Column(Float, nullable=True)
    proposed_size = Column(Float, nullable=True)       # shares/contracts
    proposed_entry = Column(Float, nullable=True)
    proposed_stop = Column(Float, nullable=True)
    proposed_target = Column(Float, nullable=True)
    rationale = Column(JSON, nullable=True)            # dict of signal contributors
    regime_snapshot = Column(JSON, nullable=True)      # regime state at signal time
    status = Column(String(20), nullable=False, default="pending", index=True)
    # statuses: pending, executed, skipped, expired, blocked
    expires_at = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)                # manual override notes

    def __repr__(self):
        return f"<SignalEvent {self.strategy_id} {self.ticker} {self.direction} {self.status}>"
