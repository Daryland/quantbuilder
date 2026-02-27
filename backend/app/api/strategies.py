import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.strategies import Strategy
from ..schemas.strategy import StrategyOut, StrategyCreate, StrategyUpdate, StrategyParamsUpdate, AutomationToggle

router = APIRouter(prefix="/strategies", tags=["strategies"])


@router.get("", response_model=list[StrategyOut])
def list_strategies(db: Session = Depends(get_db)):
    return db.query(Strategy).all()


@router.get("/{strategy_id}", response_model=StrategyOut)
def get_strategy(strategy_id: str, db: Session = Depends(get_db)):
    s = db.query(Strategy).filter(Strategy.id == strategy_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return s


@router.post("", response_model=StrategyOut)
def create_strategy(payload: StrategyCreate, db: Session = Depends(get_db)):
    if db.query(Strategy).filter(Strategy.id == payload.id).first():
        raise HTTPException(status_code=400, detail=f"Strategy '{payload.id}' already exists")
    s = Strategy(**payload.model_dump())
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


@router.put("/{strategy_id}/params")
def update_params(strategy_id: str, payload: StrategyParamsUpdate, db: Session = Depends(get_db)):
    s = db.query(Strategy).filter(Strategy.id == strategy_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Strategy not found")
    s.parameters = payload.parameters
    db.commit()
    return {"message": "Parameters updated", "strategy_id": strategy_id}


@router.put("/{strategy_id}/automation")
def toggle_automation(strategy_id: str, payload: AutomationToggle, db: Session = Depends(get_db)):
    s = db.query(Strategy).filter(Strategy.id == strategy_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Strategy not found")
    s.automation_on = payload.automation_on
    db.commit()
    return {"message": f"Automation {'enabled' if payload.automation_on else 'disabled'}", "strategy_id": strategy_id}


@router.put("/{strategy_id}/live")
def toggle_live(strategy_id: str, db: Session = Depends(get_db)):
    s = db.query(Strategy).filter(Strategy.id == strategy_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Strategy not found")
    s.is_live = not s.is_live
    db.commit()
    return {"message": f"Strategy is_live={s.is_live}", "strategy_id": strategy_id}


@router.post("/{strategy_id}/clone", response_model=StrategyOut)
def clone_strategy(strategy_id: str, new_name: str = None, db: Session = Depends(get_db)):
    s = db.query(Strategy).filter(Strategy.id == strategy_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Strategy not found")

    new_id = f"{strategy_id}_clone_{str(uuid.uuid4())[:6]}"
    clone = Strategy(
        id=new_id,
        name=new_name or f"{s.name} (Clone)",
        description=s.description,
        asset_class=s.asset_class,
        style=s.style,
        is_live=False,
        automation_on=False,
        parameters=dict(s.parameters or {}),
        regime_gates=dict(s.regime_gates or {}),
        parent_id=strategy_id,
    )
    db.add(clone)
    db.commit()
    db.refresh(clone)
    return clone
