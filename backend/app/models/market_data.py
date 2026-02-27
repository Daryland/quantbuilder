from sqlalchemy import Column, String, Float, BigInteger, DateTime, Index
from sqlalchemy.sql import func
from ..database import Base


class OHLCV(Base):
    __tablename__ = "ohlcv"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    time = Column(DateTime(timezone=True), nullable=False, index=True)
    ticker = Column(String(10), nullable=False, index=True)
    timeframe = Column(String(10), nullable=False, default="1Day")  # 1Min, 5Min, 1Hour, 1Day
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    volume = Column(BigInteger, nullable=False, default=0)
    vwap = Column(Float, nullable=True)
    source = Column(String(20), nullable=False, default="alpaca")

    __table_args__ = (
        Index("ix_ohlcv_ticker_time_tf", "ticker", "time", "timeframe", unique=True),
    )

    def __repr__(self):
        return f"<OHLCV {self.ticker} {self.time} {self.close}>"
