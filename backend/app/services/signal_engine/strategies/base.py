from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class SignalOutput:
    strategy_id: str
    ticker: str
    asset_class: str
    direction: int              # 1 = long, -1 = short
    signal_strength: float      # 0.0 - 1.0
    proposed_entry: float
    proposed_stop: float
    proposed_target: float
    proposed_size: Optional[float] = None
    rationale: dict = field(default_factory=dict)
    regime_snapshot: dict = field(default_factory=dict)
    expires_at: Optional[datetime] = None


@dataclass
class ExitDecision:
    should_exit: bool
    reason: str = ""             # stop_hit, target_hit, time_stop, trailing_stop
    exit_price: Optional[float] = None


class AbstractStrategy(ABC):
    """
    Base class for all trading strategies.
    The same class instance is used for both live signal generation and backtesting.
    """

    @property
    @abstractmethod
    def strategy_id(self) -> str:
        ...

    @property
    @abstractmethod
    def asset_class(self) -> str:
        ...

    @property
    @abstractmethod
    def style(self) -> str:
        ...

    @abstractmethod
    def generate_signals(
        self,
        universe: list[str],
        bars_by_ticker: dict[str, list[dict]],
        regime,
        account_equity: float,
        existing_tickers: list[str],
        parameters: dict,
    ) -> list[SignalOutput]:
        """
        Scan the universe and return a list of new signal candidates.
        universe: list of ticker strings
        bars_by_ticker: {ticker: [OHLCV dicts oldest→newest]}
        regime: RegimeState
        account_equity: current portfolio equity
        existing_tickers: tickers already held (avoid duplicates)
        parameters: strategy-specific parameter overrides
        """
        ...

    @abstractmethod
    def should_exit(
        self,
        position: dict,
        current_bar: dict,
        regime,
        parameters: dict,
    ) -> ExitDecision:
        """
        Given current position state and latest bar, decide if we should exit.
        position: dict with avg_entry, stop_price, target_price, highest_price, opened_at, side
        current_bar: {time, open, high, low, close, volume}
        """
        ...

    def get_default_parameters(self) -> dict:
        return {}
