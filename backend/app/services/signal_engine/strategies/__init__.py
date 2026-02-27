from .equity_trend import EquityTrendStrategy

STRATEGY_REGISTRY = {
    "equity_trend_v1": EquityTrendStrategy,
}


def get_strategy(strategy_id: str):
    cls = STRATEGY_REGISTRY.get(strategy_id)
    if cls is None:
        raise ValueError(f"Unknown strategy: {strategy_id}")
    return cls()
