from sqlalchemy import Column, String, Float, Boolean, DateTime, JSON, Integer, SmallInteger
from sqlalchemy.sql import func
from ..database import Base


class FearGreedSnapshot(Base):
    __tablename__ = "fear_greed_snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    snapshot_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    fg_value = Column(Float, nullable=False)
    fg_label = Column(String(30), nullable=False)
    # component scores (0-100)
    momentum_score = Column(Float, nullable=True)
    strength_score = Column(Float, nullable=True)
    breadth_score = Column(Float, nullable=True)
    put_call_score = Column(Float, nullable=True)
    junk_bond_score = Column(Float, nullable=True)
    volatility_score = Column(Float, nullable=True)
    safe_haven_score = Column(Float, nullable=True)

    def __repr__(self):
        return f"<FearGreed {self.fg_value} {self.fg_label} @ {self.snapshot_at}>"


class RegimeSnapshot(Base):
    __tablename__ = "regime_snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    snapshot_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    trend = Column(String(10), nullable=False, default="neutral")      # bull, bear, neutral
    volatility = Column(String(15), nullable=False, default="normal")  # low, normal, elevated, crisis
    sentiment = Column(String(20), nullable=False, default="neutral")  # extreme_fear..extreme_greed
    fg_value = Column(Float, nullable=True)
    rate_path = Column(String(15), nullable=False, default="hold")     # hiking, hold, cutting
    gex_regime = Column(String(15), nullable=True)                     # positive, negative, near_flip
    macro_risk = Column(Boolean, default=False)
    days_to_next_event = Column(Integer, nullable=True)
    next_event_type = Column(String(20), nullable=True)                # FOMC, CPI, etc.
    allowed_strategies = Column(JSON, nullable=True)

    def __repr__(self):
        return f"<Regime trend={self.trend} vol={self.volatility} sentiment={self.sentiment}>"


class RiskConfig(Base):
    __tablename__ = "risk_configs"

    id = Column(Integer, primary_key=True, default=1)  # singleton
    max_daily_loss_pct = Column(Float, default=0.02)
    max_drawdown_pct = Column(Float, default=0.15)
    max_drawdown_reduce_pct = Column(Float, default=0.10)
    max_total_positions = Column(Integer, default=20)
    max_single_position_pct = Column(Float, default=0.05)
    max_sector_concentration_pct = Column(Float, default=0.20)
    max_correlation = Column(Float, default=0.70)
    max_equities_pct = Column(Float, default=0.65)
    max_options_pct = Column(Float, default=0.30)
    max_crypto_pct = Column(Float, default=0.15)
    default_risk_per_trade_pct = Column(Float, default=0.005)
    max_risk_per_trade_pct = Column(Float, default=0.02)
    options_close_dte = Column(Integer, default=7)
    fomc_days_block_options = Column(Integer, default=3)
    fomc_equity_size_reduction = Column(Float, default=0.30)
    circuit_breaker_enabled = Column(Boolean, default=True)
    circuit_breaker_action = Column(String(20), default="pause")  # pause, reduce_50pct, close_all
    auto_execute_window_sec = Column(Integer, default=30)
    training_mode = Column(Boolean, default=False)
    training_mode_size_pct = Column(Float, default=0.10)
    global_automation_on = Column(Boolean, default=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
