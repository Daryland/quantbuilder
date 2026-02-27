from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..schemas.portfolio import PortfolioSummary, PositionOut, RiskUtilization
from ..models.orders import Position
from ..models.signals import SignalEvent
from ..models.alt_data import RiskConfig
from ..services.oms.brokers.alpaca import get_alpaca_adapter
from ..services.risk_engine.risk_manager import check_circuit_breakers
from ..services.signal_engine.regime import get_latest_regime

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


@router.get("/summary", response_model=PortfolioSummary)
def get_portfolio_summary(db: Session = Depends(get_db)):
    broker = get_alpaca_adapter()
    account = broker.get_account()
    open_count = db.query(Position).filter(Position.status == "open").count()
    pending_signals = db.query(SignalEvent).filter(SignalEvent.status == "pending").count()

    return PortfolioSummary(
        equity=account.equity,
        cash=account.cash,
        buying_power=account.buying_power,
        daily_pl=account.daily_pl,
        daily_pl_pct=account.daily_pl_pct,
        portfolio_value=account.portfolio_value,
        open_positions_count=open_count,
        pending_signals_count=pending_signals,
    )


@router.get("/positions", response_model=list[PositionOut])
def get_positions(db: Session = Depends(get_db)):
    positions = db.query(Position).filter(Position.status == "open").all()
    return positions


@router.get("/risk-utilization", response_model=RiskUtilization)
def get_risk_utilization(db: Session = Depends(get_db)):
    broker = get_alpaca_adapter()
    account = broker.get_account()
    equity = account.equity or 1.0

    risk_config = db.query(RiskConfig).filter(RiskConfig.id == 1).first()
    if not risk_config:
        from ..config import settings
        class DefaultRisk:
            max_daily_loss_pct = settings.risk_max_daily_loss_pct
            max_drawdown_pct = settings.risk_max_drawdown_pct
            max_drawdown_reduce_pct = settings.risk_max_drawdown_reduce_pct
            max_total_positions = settings.risk_max_positions
            max_single_position_pct = settings.risk_max_single_position_pct
            max_equities_pct = settings.risk_max_equities_pct
            max_options_pct = settings.risk_max_options_pct
            max_crypto_pct = settings.risk_max_crypto_pct
        risk_config = DefaultRisk()

    positions = db.query(Position).filter(Position.status == "open").all()

    # Capital by asset class
    def class_pct(cls):
        val = sum(
            (p.quantity * (p.current_price or p.avg_entry))
            for p in positions if p.asset_class == cls
        )
        return val / equity if equity > 0 else 0.0

    daily_pl_pct = account.daily_pl_pct / 100  # convert to fraction

    # Approximate drawdown (would need HWM tracking for accuracy)
    from ..models.alt_data import RegimeSnapshot
    regime = get_latest_regime(db)

    cb = check_circuit_breakers(
        daily_pnl_pct=daily_pl_pct,
        drawdown_pct=0.0,  # Phase 1: placeholder
        regime=regime,
        risk_config=risk_config,
    )

    return RiskUtilization(
        daily_pl_pct=round(daily_pl_pct * 100, 2),
        daily_pl_limit_pct=round(risk_config.max_daily_loss_pct * 100, 2),
        drawdown_pct=0.0,
        drawdown_limit_pct=round(risk_config.max_drawdown_pct * 100, 2),
        total_positions=len(positions),
        max_positions=risk_config.max_total_positions,
        equities_pct=round(class_pct("equities") * 100, 1),
        equities_limit_pct=round(risk_config.max_equities_pct * 100, 1),
        options_pct=round(class_pct("options") * 100, 1),
        options_limit_pct=round(risk_config.max_options_pct * 100, 1),
        crypto_pct=round(class_pct("crypto") * 100, 1),
        crypto_limit_pct=round(risk_config.max_crypto_pct * 100, 1),
        circuit_breaker_active=cb.triggered,
        circuit_breaker_level=cb.level,
        circuit_breaker_message=cb.message,
    )
