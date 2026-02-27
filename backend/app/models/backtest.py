import uuid
from sqlalchemy import Column, String, DateTime, JSON, Float
from sqlalchemy.sql import func
from ..database import Base


def generate_uuid():
    return str(uuid.uuid4())


class BacktestRun(Base):
    __tablename__ = "backtest_runs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    strategy_id = Column(String(50), nullable=False, index=True)
    config = Column(JSON, nullable=False)        # full run config snapshot
    status = Column(String(20), nullable=False, default="queued", index=True)
    # statuses: queued, running, done, failed
    error_message = Column(String(500), nullable=True)
    results = Column(JSON, nullable=True)        # summary stats dict
    equity_curve = Column(JSON, nullable=True)   # [{date, equity, drawdown}, ...]
    trade_log = Column(JSON, nullable=True)      # list of trade dicts
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    def __repr__(self):
        return f"<BacktestRun {self.id} {self.strategy_id} {self.status}>"
