from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class OrderIntent:
    ticker: str
    side: str                    # "buy" or "sell"
    quantity: float
    order_type: str = "market"   # "market", "limit", "stop_limit"
    limit_price: Optional[float] = None
    stop_price: Optional[float] = None
    time_in_force: str = "day"
    strategy_id: Optional[str] = None
    signal_id: Optional[str] = None


@dataclass
class BrokerOrderResult:
    success: bool
    broker_order_id: Optional[str] = None
    status: str = "unknown"
    filled_price: Optional[float] = None
    filled_qty: Optional[float] = None
    error_message: Optional[str] = None
    raw_response: Optional[dict] = None


@dataclass
class AccountSummary:
    equity: float
    cash: float
    buying_power: float
    portfolio_value: float
    daily_pl: float
    daily_pl_pct: float
    currency: str = "USD"


@dataclass
class PositionData:
    ticker: str
    side: str
    quantity: float
    avg_entry: float
    current_price: float
    unrealized_pl: float
    unrealized_pl_pct: float
    market_value: float


class BrokerAdapter(ABC):

    @abstractmethod
    def place_order(self, intent: OrderIntent) -> BrokerOrderResult:
        ...

    @abstractmethod
    def cancel_order(self, broker_order_id: str) -> bool:
        ...

    @abstractmethod
    def get_positions(self) -> list[PositionData]:
        ...

    @abstractmethod
    def get_account(self) -> AccountSummary:
        ...

    @abstractmethod
    def get_order_status(self, broker_order_id: str) -> BrokerOrderResult:
        ...

    @abstractmethod
    def test_connection(self) -> bool:
        ...
