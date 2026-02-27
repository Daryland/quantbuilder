from sqlalchemy import Column, String, Boolean, DateTime, JSON, Float
from sqlalchemy.sql import func
from ..database import Base


class Strategy(Base):
    __tablename__ = "strategies"

    id = Column(String(50), primary_key=True)
    name = Column(String(100), nullable=False)
    description = Column(String(500), nullable=True)
    asset_class = Column(String(20), nullable=False, default="equities")
    style = Column(String(30), nullable=False, default="trend_following")
    # styles: trend_following, mean_reversion, options_income, event_driven, squeeze, crypto_trend
    is_live = Column(Boolean, default=False)
    automation_on = Column(Boolean, default=False)
    parameters = Column(JSON, nullable=False, default=dict)
    regime_gates = Column(JSON, nullable=True, default=dict)
    performance_cache = Column(JSON, nullable=True)  # cached perf metrics
    parent_id = Column(String(50), nullable=True)    # for clones
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):
        return f"<Strategy {self.id} auto={self.automation_on}>"
