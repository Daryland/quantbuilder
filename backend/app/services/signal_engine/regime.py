from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
import logging

logger = logging.getLogger(__name__)


@dataclass
class RegimeState:
    trend: str = "neutral"          # bull, bear, neutral
    volatility: str = "normal"      # low, normal, elevated, crisis
    sentiment: str = "neutral"      # extreme_fear, fear, neutral, greed, extreme_greed
    fg_value: float = 50.0
    rate_path: str = "hold"         # hiking, hold, cutting
    gex_regime: str = "unknown"     # positive, negative, near_flip, unknown
    macro_risk: bool = False
    days_to_next_event: Optional[int] = None
    next_event_type: Optional[str] = None
    allowed_strategies: list = field(default_factory=list)
    computed_at: Optional[str] = None

    @property
    def is_tradeable(self) -> bool:
        return self.volatility != "crisis"

    @property
    def size_multiplier(self) -> float:
        """Returns a multiplier for position sizing based on regime."""
        mult = 1.0
        if self.volatility == "elevated":
            mult *= 0.70
        if self.volatility == "crisis":
            mult *= 0.25
        if self.macro_risk:
            mult *= 0.70
        if self.sentiment == "extreme_greed":
            mult *= 0.80  # tighten up at extremes
        return round(mult, 2)

    def to_dict(self) -> dict:
        return {
            "trend": self.trend,
            "volatility": self.volatility,
            "sentiment": self.sentiment,
            "fg_value": self.fg_value,
            "rate_path": self.rate_path,
            "gex_regime": self.gex_regime,
            "macro_risk": self.macro_risk,
            "days_to_next_event": self.days_to_next_event,
            "next_event_type": self.next_event_type,
            "allowed_strategies": self.allowed_strategies,
            "is_tradeable": self.is_tradeable,
            "size_multiplier": self.size_multiplier,
            "computed_at": self.computed_at,
        }


def compute_regime(db: Session) -> RegimeState:
    """
    Compute the current market regime from available data sources.
    Phase 1: SPY trend (50/200 SMA) + Fear & Greed.
    Phase 2+: Add GEX, FedWatch, Elliott Wave.
    """
    from ..data_ingestion.alpaca_data import get_bars_df, compute_indicators
    from ..data_ingestion.fear_greed import get_latest_fear_greed
    from ...models.alt_data import RegimeSnapshot

    regime = RegimeState(computed_at=datetime.now(timezone.utc).isoformat())

    # --- FEAR & GREED ---
    fg = get_latest_fear_greed(db)
    fg_value = fg.get("fg_value", 50.0)
    regime.fg_value = fg_value

    if fg_value <= 25:
        regime.sentiment = "extreme_fear"
    elif fg_value <= 40:
        regime.sentiment = "fear"
    elif fg_value <= 60:
        regime.sentiment = "neutral"
    elif fg_value <= 75:
        regime.sentiment = "greed"
    else:
        regime.sentiment = "extreme_greed"

    # --- TREND (SPY SMA50 vs SMA200) ---
    spy_bars = get_bars_df(db, "SPY", timeframe="1Day", limit=252)
    if len(spy_bars) >= 200:
        indicators = compute_indicators(spy_bars)
        sma50 = indicators.get("sma50", [])
        sma200 = indicators.get("sma200", [])

        if sma50 and sma200:
            latest_sma50 = next((v for v in reversed(sma50) if v is not None), None)
            latest_sma200 = next((v for v in reversed(sma200) if v is not None), None)
            latest_close = spy_bars[-1]["close"] if spy_bars else None

            if latest_sma50 and latest_sma200 and latest_close:
                if latest_close > latest_sma50 > latest_sma200:
                    regime.trend = "bull"
                elif latest_close < latest_sma50 < latest_sma200:
                    regime.trend = "bear"
                else:
                    regime.trend = "neutral"

        # --- VOLATILITY (RSI proxy + price action) ---
        rsi14 = indicators.get("rsi14", [])
        atr14 = indicators.get("atr14", [])
        latest_rsi = next((v for v in reversed(rsi14) if v is not None), None)
        latest_atr = next((v for v in reversed(atr14) if v is not None), None)

        if latest_atr and latest_close:
            atr_pct = (latest_atr / latest_close) * 100
            if atr_pct < 0.5:
                regime.volatility = "low"
            elif atr_pct < 1.2:
                regime.volatility = "normal"
            elif atr_pct < 2.5:
                regime.volatility = "elevated"
            else:
                regime.volatility = "crisis"
    else:
        logger.warning("Insufficient SPY data for regime computation — using defaults")

    # --- ALLOWED STRATEGIES ---
    regime.allowed_strategies = _compute_allowed_strategies(regime)

    # --- PERSIST ---
    snapshot = RegimeSnapshot(
        snapshot_at=datetime.now(timezone.utc),
        trend=regime.trend,
        volatility=regime.volatility,
        sentiment=regime.sentiment,
        fg_value=regime.fg_value,
        rate_path=regime.rate_path,
        gex_regime=regime.gex_regime,
        macro_risk=regime.macro_risk,
        days_to_next_event=regime.days_to_next_event,
        next_event_type=regime.next_event_type,
        allowed_strategies=regime.allowed_strategies,
    )
    db.add(snapshot)
    db.commit()

    logger.info(f"Regime computed: trend={regime.trend} vol={regime.volatility} sentiment={regime.sentiment}")
    return regime


def _compute_allowed_strategies(regime: RegimeState) -> list[str]:
    allowed = []

    if regime.volatility == "crisis":
        return []  # circuit breaker

    if regime.trend in ["bull", "neutral"]:
        allowed.append("equity_trend_v1")

    if regime.volatility in ["normal", "elevated"] and regime.gex_regime == "positive":
        allowed.append("options_income_v1")

    if regime.trend != "bear":
        allowed.append("crypto_trend_v1")

    return allowed


def get_latest_regime(db: Session) -> RegimeState:
    """Return cached latest regime, or compute if none exists."""
    from ...models.alt_data import RegimeSnapshot
    row = db.query(RegimeSnapshot).order_by(RegimeSnapshot.snapshot_at.desc()).first()
    if row:
        return RegimeState(
            trend=row.trend,
            volatility=row.volatility,
            sentiment=row.sentiment,
            fg_value=row.fg_value or 50.0,
            rate_path=row.rate_path,
            gex_regime=row.gex_regime or "unknown",
            macro_risk=row.macro_risk or False,
            days_to_next_event=row.days_to_next_event,
            next_event_type=row.next_event_type,
            allowed_strategies=row.allowed_strategies or [],
            computed_at=row.snapshot_at.isoformat() if row.snapshot_at else None,
        )
    return RegimeState()
