import threading
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from ..database import get_db
from ..models.backtest import BacktestRun
from ..models.strategies import Strategy
from ..schemas.backtest import BacktestConfig, BacktestRunOut, BacktestPromoteRequest
from ..services.backtest.engine import run_backtest

router = APIRouter(prefix="/backtest", tags=["backtest"])


@router.post("/run", response_model=BacktestRunOut)
def start_backtest(config: BacktestConfig, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    run = BacktestRun(
        strategy_id=config.strategy_id,
        config=config.model_dump(),
        status="queued",
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    background_tasks.add_task(_run_backtest_task, run.id, config.model_dump())
    return run


@router.get("/runs", response_model=list[BacktestRunOut])
def list_runs(db: Session = Depends(get_db)):
    return db.query(BacktestRun).order_by(BacktestRun.created_at.desc()).limit(20).all()


@router.get("/runs/{run_id}", response_model=BacktestRunOut)
def get_run(run_id: str, db: Session = Depends(get_db)):
    run = db.query(BacktestRun).filter(BacktestRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Backtest run not found")
    return run


@router.post("/runs/{run_id}/promote")
def promote_to_live(run_id: str, payload: BacktestPromoteRequest, db: Session = Depends(get_db)):
    run = db.query(BacktestRun).filter(BacktestRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Backtest run not found")
    if run.status != "done":
        raise HTTPException(status_code=400, detail="Backtest must complete successfully before promoting")

    config = run.config or {}
    from ..services.signal_engine.strategies import STRATEGY_REGISTRY
    source_id = run.strategy_id

    strategy = Strategy(
        id=payload.new_strategy_id,
        name=payload.new_strategy_name,
        asset_class="equities",
        style="trend_following",
        is_live=True,
        automation_on=False,
        parameters=config.get("parameters", {}),
        parent_id=source_id,
    )
    db.add(strategy)
    db.commit()
    return {"message": "Strategy promoted to live", "strategy_id": payload.new_strategy_id}


def _run_backtest_task(run_id: str, config: dict):
    from ..database import SessionLocal
    db = SessionLocal()
    run = db.query(BacktestRun).filter(BacktestRun.id == run_id).first()
    if not run:
        db.close()
        return
    try:
        run.status = "running"
        run.started_at = datetime.now(timezone.utc)
        db.commit()

        result = run_backtest(config, db)

        run.status = "done"
        run.results = result.get("results")
        run.equity_curve = result.get("equity_curve")
        run.trade_log = result.get("trade_log")
        run.completed_at = datetime.now(timezone.utc)
        if "error" in result:
            run.status = "failed"
            run.error_message = result["error"]

    except Exception as e:
        run.status = "failed"
        run.error_message = str(e)
    finally:
        db.commit()
        db.close()
