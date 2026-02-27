import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
import pytz

logger = logging.getLogger(__name__)
ET = pytz.timezone("America/New_York")


def create_scheduler(app=None) -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone=ET)

    # --- PRE-MARKET: sync market data ---
    scheduler.add_job(
        _job_sync_market_data,
        CronTrigger(hour=6, minute=30, timezone=ET),
        id="sync_market_data",
        name="Sync OHLCV market data",
        replace_existing=True,
    )

    # --- PRE-MARKET: sync Fear & Greed ---
    scheduler.add_job(
        _job_sync_fear_greed,
        CronTrigger(hour=9, minute=0, timezone=ET),
        id="sync_fear_greed",
        name="Sync Fear & Greed index",
        replace_existing=True,
    )

    # --- COMPUTE REGIME ---
    scheduler.add_job(
        _job_compute_regime,
        CronTrigger(hour=9, minute=25, timezone=ET),
        id="compute_regime",
        name="Compute market regime",
        replace_existing=True,
    )

    # --- MARKET OPEN: run signal scan ---
    scheduler.add_job(
        _job_signal_scan,
        CronTrigger(hour=9, minute=35, timezone=ET),
        id="signal_scan_open",
        name="Signal scan - market open",
        replace_existing=True,
    )

    # --- INTRADAY: refresh signals every 15 min (market hours) ---
    scheduler.add_job(
        _job_signal_scan,
        CronTrigger(
            minute="*/15", hour="10-15",
            day_of_week="mon-fri",
            timezone=ET,
        ),
        id="signal_scan_intraday",
        name="Signal scan - intraday",
        replace_existing=True,
    )

    # --- INTRADAY: sync order fills every 2 min ---
    scheduler.add_job(
        _job_sync_fills,
        CronTrigger(
            minute="*/2", hour="9-16",
            day_of_week="mon-fri",
            timezone=ET,
        ),
        id="sync_fills",
        name="Sync order fills",
        replace_existing=True,
    )

    # --- EOD: expire old signals, sync positions ---
    scheduler.add_job(
        _job_eod_batch,
        CronTrigger(hour=16, minute=35, timezone=ET),
        id="eod_batch",
        name="EOD batch processing",
        replace_existing=True,
    )

    return scheduler


def _get_db():
    from .database import SessionLocal
    return SessionLocal()


def _job_sync_market_data():
    logger.info("Scheduler: starting market data sync")
    db = _get_db()
    try:
        from .services.data_ingestion.alpaca_data import sync_market_data
        result = sync_market_data(db)
        logger.info(f"Market data sync complete: {result}")
    except Exception as e:
        logger.error(f"Market data sync failed: {e}")
    finally:
        db.close()


def _job_sync_fear_greed():
    logger.info("Scheduler: syncing Fear & Greed")
    db = _get_db()
    try:
        from .services.data_ingestion.fear_greed import sync_fear_greed
        snapshot = sync_fear_greed(db)
        logger.info(f"F&G synced: {snapshot.fg_value} ({snapshot.fg_label})")
    except Exception as e:
        logger.error(f"Fear & Greed sync failed: {e}")
    finally:
        db.close()


def _job_compute_regime():
    logger.info("Scheduler: computing regime")
    db = _get_db()
    try:
        from .services.signal_engine.regime import compute_regime
        regime = compute_regime(db)
        logger.info(f"Regime: trend={regime.trend} vol={regime.volatility} sentiment={regime.sentiment}")
    except Exception as e:
        logger.error(f"Regime computation failed: {e}")
    finally:
        db.close()


def _job_signal_scan():
    logger.info("Scheduler: running signal scan")
    db = _get_db()
    try:
        from .services.signal_engine.regime import get_latest_regime
        from .services.signal_engine.strategies import get_strategy
        from .services.data_ingestion.alpaca_data import get_bars_df, DEFAULT_UNIVERSE
        from .services.oms.brokers.alpaca import get_alpaca_adapter
        from .models.strategies import Strategy
        from .models.signals import SignalEvent
        from .models.orders import Position
        from .models.alt_data import RiskConfig
        from datetime import datetime, timezone, timedelta

        regime = get_latest_regime(db)
        if not regime.is_tradeable:
            logger.info("Signal scan skipped: regime not tradeable")
            return

        risk_config = db.query(RiskConfig).filter(RiskConfig.id == 1).first()
        if not risk_config or not risk_config.global_automation_on:
            logger.info("Global automation is OFF — scanning signals but not auto-executing")

        # Get account equity
        adapter = get_alpaca_adapter()
        account = adapter.get_account()
        equity = account.equity or 100000.0

        # Get existing open positions
        open_positions = [
            p.ticker for p in db.query(Position).filter(Position.status == "open").all()
        ]

        # Load strategies marked as live
        live_strategies = db.query(Strategy).filter(Strategy.is_live == True).all()
        if not live_strategies:
            logger.info("No live strategies configured")
            return

        # Load bars for universe
        bars_by_ticker = {}
        for ticker in DEFAULT_UNIVERSE:
            bars = get_bars_df(db, ticker, "1Day", limit=252)
            if bars:
                bars_by_ticker[ticker] = bars

        # Expire old pending signals
        cutoff = datetime.now(timezone.utc) - timedelta(days=2)
        db.query(SignalEvent).filter(
            SignalEvent.status == "pending",
            SignalEvent.created_at < cutoff,
        ).update({"status": "expired"})
        db.commit()

        for strat_config in live_strategies:
            if not strat_config.automation_on and risk_config and not risk_config.global_automation_on:
                continue

            try:
                strategy = get_strategy(strat_config.id)
            except ValueError:
                continue

            params = strat_config.parameters or {}
            signals = strategy.generate_signals(
                universe=DEFAULT_UNIVERSE,
                bars_by_ticker=bars_by_ticker,
                regime=regime,
                account_equity=equity,
                existing_tickers=open_positions,
                parameters=params,
            )

            for sig in signals:
                existing = db.query(SignalEvent).filter(
                    SignalEvent.ticker == sig.ticker,
                    SignalEvent.strategy_id == sig.strategy_id,
                    SignalEvent.status == "pending",
                ).first()
                if existing:
                    continue

                signal_record = SignalEvent(
                    strategy_id=sig.strategy_id,
                    ticker=sig.ticker,
                    asset_class=sig.asset_class,
                    direction=sig.direction,
                    signal_strength=sig.signal_strength,
                    proposed_size=sig.proposed_size,
                    proposed_entry=sig.proposed_entry,
                    proposed_stop=sig.proposed_stop,
                    proposed_target=sig.proposed_target,
                    rationale=sig.rationale,
                    regime_snapshot=sig.regime_snapshot,
                    status="pending",
                    expires_at=sig.expires_at,
                )
                db.add(signal_record)

            db.commit()
            logger.info(f"Signal scan: {strat_config.id} generated {len(signals)} signals")

    except Exception as e:
        logger.error(f"Signal scan failed: {e}", exc_info=True)
    finally:
        db.close()


def _job_sync_fills():
    db = _get_db()
    try:
        from .services.oms.oms import sync_order_fills, sync_positions_from_broker
        fills = sync_order_fills(db)
        if fills:
            logger.info(f"Synced {fills} order fills")
        sync_positions_from_broker(db)
    except Exception as e:
        logger.error(f"Fill sync failed: {e}")
    finally:
        db.close()


def _job_eod_batch():
    logger.info("Scheduler: running EOD batch")
    db = _get_db()
    try:
        from .services.oms.oms import sync_positions_from_broker
        sync_positions_from_broker(db)
        logger.info("EOD batch complete")
    except Exception as e:
        logger.error(f"EOD batch failed: {e}")
    finally:
        db.close()
