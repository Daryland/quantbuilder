import httpx
import logging
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from ...models.alt_data import FearGreedSnapshot

logger = logging.getLogger(__name__)

CNN_FG_URL = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"


def fetch_fear_greed() -> dict:
    """
    Fetch CNN Fear & Greed index data.
    Returns normalized dict with fg_value, fg_label, and component scores.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json",
        "Referer": "https://www.cnn.com/markets/fear-and-greed",
    }
    try:
        with httpx.Client(timeout=15.0, follow_redirects=True) as client:
            response = client.get(CNN_FG_URL, headers=headers)
            response.raise_for_status()
            data = response.json()

        fg = data.get("fear_and_greed", {})
        fg_value = float(fg.get("score", 50))

        def label(score):
            if score <= 25:
                return "Extreme Fear"
            elif score <= 40:
                return "Fear"
            elif score <= 60:
                return "Neutral"
            elif score <= 75:
                return "Greed"
            else:
                return "Extreme Greed"

        # Extract component scores if available
        indicators = data.get("fear_and_greed_historical", {})
        components = {}
        for item in data.get("indicators", []):
            name = item.get("id", "")
            score = item.get("score", None)
            if name and score is not None:
                components[name] = float(score)

        return {
            "fg_value": fg_value,
            "fg_label": label(fg_value),
            "momentum_score": components.get("market_momentum_sp500", None),
            "strength_score": components.get("stock_price_strength", None),
            "breadth_score": components.get("stock_price_breadth", None),
            "put_call_score": components.get("put_and_call_options", None),
            "junk_bond_score": components.get("junk_bond_demand", None),
            "volatility_score": components.get("market_volatility_vix", None),
            "safe_haven_score": components.get("safe_haven_demand", None),
        }

    except Exception as e:
        logger.error(f"Fear & Greed fetch error: {e}")
        return {"fg_value": 50.0, "fg_label": "Neutral"}


def sync_fear_greed(db: Session) -> FearGreedSnapshot:
    """Fetch F&G and persist to database."""
    data = fetch_fear_greed()

    snapshot = FearGreedSnapshot(
        snapshot_at=datetime.now(timezone.utc),
        fg_value=data.get("fg_value", 50.0),
        fg_label=data.get("fg_label", "Neutral"),
        momentum_score=data.get("momentum_score"),
        strength_score=data.get("strength_score"),
        breadth_score=data.get("breadth_score"),
        put_call_score=data.get("put_call_score"),
        junk_bond_score=data.get("junk_bond_score"),
        volatility_score=data.get("volatility_score"),
        safe_haven_score=data.get("safe_haven_score"),
    )
    db.add(snapshot)
    db.commit()
    db.refresh(snapshot)
    logger.info(f"Fear & Greed synced: {snapshot.fg_value} ({snapshot.fg_label})")
    return snapshot


def get_latest_fear_greed(db: Session) -> dict:
    """Get the most recent F&G snapshot from DB."""
    row = db.query(FearGreedSnapshot).order_by(FearGreedSnapshot.snapshot_at.desc()).first()
    if row:
        return {
            "fg_value": row.fg_value,
            "fg_label": row.fg_label,
            "snapshot_at": row.snapshot_at.isoformat() if row.snapshot_at else None,
        }
    return {"fg_value": 50.0, "fg_label": "Neutral", "snapshot_at": None}
