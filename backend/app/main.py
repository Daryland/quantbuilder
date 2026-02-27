import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
from .database import init_db
from .websocket import manager
from .api import portfolio, regime, signals, strategies, orders, backtest, settings as settings_router
from .scheduler import create_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)

scheduler = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global scheduler

    # Initialize database
    logger.info("Initializing database...")
    init_db()
    _seed_default_data()

    # Start scheduler
    logger.info("Starting scheduler...")
    scheduler = create_scheduler(app)
    scheduler.start()
    logger.info("Scheduler started.")

    yield

    # Cleanup
    if scheduler and scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped.")


def _seed_default_data():
    """Seed the database with default strategy and risk config on first run."""
    from .database import SessionLocal
    from .models.strategies import Strategy
    from .models.alt_data import RiskConfig

    db = SessionLocal()
    try:
        # Default risk config
        if not db.query(RiskConfig).filter(RiskConfig.id == 1).first():
            config = RiskConfig(id=1)
            db.add(config)
            db.commit()
            logger.info("Default risk config created")

        # Default equity trend strategy
        if not db.query(Strategy).filter(Strategy.id == "equity_trend_v1").first():
            from .services.signal_engine.strategies.equity_trend import DEFAULT_PARAMS
            strategy = Strategy(
                id="equity_trend_v1",
                name="Equity Trend v1",
                description="Rules-based equity trend following: SMA golden cross + RSI + volume confirmation",
                asset_class="equities",
                style="trend_following",
                is_live=True,
                automation_on=False,
                parameters=DEFAULT_PARAMS,
                regime_gates={
                    "trend": ["bull", "neutral"],
                    "volatility": ["low", "normal"],
                },
            )
            db.add(strategy)
            db.commit()
            logger.info("Default strategy equity_trend_v1 created")
    except Exception as e:
        logger.error(f"Seed data error: {e}")
        db.rollback()
    finally:
        db.close()


app = FastAPI(
    title="QuantBuilder API",
    description="Automated multi-asset trading system",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(portfolio.router, prefix="/api")
app.include_router(regime.router, prefix="/api")
app.include_router(signals.router, prefix="/api")
app.include_router(strategies.router, prefix="/api")
app.include_router(orders.router, prefix="/api")
app.include_router(backtest.router, prefix="/api")
app.include_router(settings_router.router, prefix="/api")


@app.get("/api/health")
def health_check():
    return {"status": "ok", "version": "0.1.0"}


@app.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # Echo ping/pong for keepalive
            if data == "ping":
                await manager.send_personal(websocket, "pong", {})
    except WebSocketDisconnect:
        manager.disconnect(websocket)


# __init__ files for packages
