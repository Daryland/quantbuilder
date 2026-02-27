import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy.orm import Session
from ...models.market_data import OHLCV

logger = logging.getLogger(__name__)

# Default universe for equity screening
DEFAULT_UNIVERSE = [
    "SPY", "QQQ", "IWM", "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META",
    "TSLA", "AMD", "SMCI", "ARM", "PLTR", "COIN", "MSTR", "SOFI", "RIVN",
    "SHOP", "SNOW", "CRWD", "NET", "DKNG", "RBLX", "UBER", "LYFT",
    "GLD", "SLV", "TLT", "XLF", "XLE", "XLK", "XLV", "XLI",
]


def sync_market_data(
    db: Session,
    tickers: Optional[list[str]] = None,
    timeframe: str = "1Day",
    lookback_days: int = 365,
) -> dict:
    """
    Fetch OHLCV bars from Alpaca and upsert into database.
    Returns summary: {synced: int, failed: list[str]}
    """
    from ..oms.brokers.alpaca import get_alpaca_adapter

    adapter = get_alpaca_adapter()
    universe = tickers or DEFAULT_UNIVERSE
    synced_count = 0
    failed = []

    start = (datetime.now(timezone.utc) - timedelta(days=lookback_days)).isoformat()

    for ticker in universe:
        try:
            bars = adapter.get_bars(ticker, timeframe=timeframe, start=start)
            if not bars:
                logger.warning(f"No bars returned for {ticker}")
                failed.append(ticker)
                continue

            for bar in bars:
                existing = (
                    db.query(OHLCV)
                    .filter(
                        OHLCV.ticker == ticker,
                        OHLCV.time == bar["time"],
                        OHLCV.timeframe == timeframe,
                    )
                    .first()
                )
                if existing:
                    existing.open = bar["open"]
                    existing.high = bar["high"]
                    existing.low = bar["low"]
                    existing.close = bar["close"]
                    existing.volume = bar["volume"]
                    existing.vwap = bar.get("vwap")
                else:
                    record = OHLCV(
                        time=bar["time"],
                        ticker=ticker,
                        timeframe=timeframe,
                        open=bar["open"],
                        high=bar["high"],
                        low=bar["low"],
                        close=bar["close"],
                        volume=bar["volume"],
                        vwap=bar.get("vwap"),
                        source="alpaca",
                    )
                    db.add(record)

            db.commit()
            synced_count += 1
            logger.info(f"Synced {len(bars)} bars for {ticker}")

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to sync {ticker}: {e}")
            failed.append(ticker)

    return {"synced": synced_count, "failed": failed, "total": len(universe)}


def get_bars_df(db: Session, ticker: str, timeframe: str = "1Day", limit: int = 252):
    """
    Retrieve OHLCV bars from DB as list of dicts, newest-first.
    """
    rows = (
        db.query(OHLCV)
        .filter(OHLCV.ticker == ticker, OHLCV.timeframe == timeframe)
        .order_by(OHLCV.time.desc())
        .limit(limit)
        .all()
    )
    bars = [
        {
            "time": r.time,
            "open": r.open,
            "high": r.high,
            "low": r.low,
            "close": r.close,
            "volume": r.volume,
            "vwap": r.vwap,
        }
        for r in rows
    ]
    bars.reverse()  # oldest first
    return bars


def compute_indicators(bars: list[dict]) -> dict:
    """
    Compute technical indicators from a list of OHLCV dicts.
    Returns dict of indicator arrays.
    """
    if len(bars) < 20:
        return {}

    closes = [b["close"] for b in bars]
    volumes = [b["volume"] for b in bars]
    highs = [b["high"] for b in bars]
    lows = [b["low"] for b in bars]

    def sma(data, period):
        if len(data) < period:
            return [None] * len(data)
        result = [None] * (period - 1)
        for i in range(period - 1, len(data)):
            result.append(sum(data[i - period + 1 : i + 1]) / period)
        return result

    def rsi(data, period=14):
        if len(data) < period + 1:
            return [None] * len(data)
        gains, losses = [], []
        for i in range(1, len(data)):
            delta = data[i] - data[i - 1]
            gains.append(max(delta, 0))
            losses.append(max(-delta, 0))
        result = [None] * period
        avg_gain = sum(gains[:period]) / period
        avg_loss = sum(losses[:period]) / period
        for i in range(period, len(data) - 1):
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period
            if avg_loss == 0:
                result.append(100.0)
            else:
                rs = avg_gain / avg_loss
                result.append(100 - 100 / (1 + rs))
        return result

    def atr(highs, lows, closes, period=14):
        if len(closes) < period + 1:
            return [None] * len(closes)
        trs = []
        for i in range(1, len(closes)):
            tr = max(
                highs[i] - lows[i],
                abs(highs[i] - closes[i - 1]),
                abs(lows[i] - closes[i - 1]),
            )
            trs.append(tr)
        result = [None] * (period)
        avg = sum(trs[:period]) / period
        result.append(avg)
        for i in range(period, len(trs)):
            avg = (avg * (period - 1) + trs[i]) / period
            result.append(avg)
        return result

    sma20 = sma(closes, 20)
    sma50 = sma(closes, 50)
    sma200 = sma(closes, 200)
    rsi14 = rsi(closes, 14)
    atr14 = atr(highs, lows, closes, 14)
    avg_vol_20 = sma(volumes, 20)

    return {
        "sma20": sma20,
        "sma50": sma50,
        "sma200": sma200,
        "rsi14": rsi14,
        "atr14": atr14,
        "avg_vol_20": avg_vol_20,
    }
