import logging
from typing import Optional
from .base import BrokerAdapter, OrderIntent, BrokerOrderResult, AccountSummary, PositionData

logger = logging.getLogger(__name__)


class AlpacaAdapter(BrokerAdapter):

    def __init__(self, api_key: str, secret_key: str, paper: bool = True, base_url: Optional[str] = None):
        self.api_key = api_key
        self.secret_key = secret_key
        self.paper = paper
        self._client = None
        self._trading_client = None
        self._data_client = None

        if base_url:
            self.base_url = base_url
        elif paper:
            self.base_url = "https://paper-api.alpaca.markets"
        else:
            self.base_url = "https://api.alpaca.markets"

    def _get_trading_client(self):
        if self._trading_client is None:
            try:
                from alpaca.trading.client import TradingClient
                self._trading_client = TradingClient(
                    api_key=self.api_key,
                    secret_key=self.secret_key,
                    paper=self.paper,
                )
            except ImportError:
                raise RuntimeError("alpaca-py not installed. Run: pip install alpaca-py")
        return self._trading_client

    def _get_data_client(self):
        if self._data_client is None:
            try:
                from alpaca.data.historical import StockHistoricalDataClient
                self._data_client = StockHistoricalDataClient(
                    api_key=self.api_key,
                    secret_key=self.secret_key,
                )
            except ImportError:
                raise RuntimeError("alpaca-py not installed. Run: pip install alpaca-py")
        return self._data_client

    def place_order(self, intent: OrderIntent) -> BrokerOrderResult:
        try:
            from alpaca.trading.requests import MarketOrderRequest, LimitOrderRequest
            from alpaca.trading.enums import OrderSide, TimeInForce

            client = self._get_trading_client()
            side = OrderSide.BUY if intent.side.lower() == "buy" else OrderSide.SELL
            tif = TimeInForce.DAY if intent.time_in_force == "day" else TimeInForce.GTC

            if intent.order_type == "market":
                request = MarketOrderRequest(
                    symbol=intent.ticker,
                    qty=intent.quantity,
                    side=side,
                    time_in_force=tif,
                )
            elif intent.order_type == "limit":
                request = LimitOrderRequest(
                    symbol=intent.ticker,
                    qty=intent.quantity,
                    side=side,
                    time_in_force=tif,
                    limit_price=intent.limit_price,
                )
            else:
                return BrokerOrderResult(
                    success=False,
                    error_message=f"Unsupported order type: {intent.order_type}"
                )

            order = client.submit_order(order_data=request)
            logger.info(f"Order placed: {order.id} {intent.ticker} {intent.side} {intent.quantity}")

            return BrokerOrderResult(
                success=True,
                broker_order_id=str(order.id),
                status=str(order.status),
                raw_response={"id": str(order.id), "status": str(order.status)},
            )

        except Exception as e:
            logger.error(f"Alpaca place_order error: {e}")
            return BrokerOrderResult(success=False, error_message=str(e))

    def cancel_order(self, broker_order_id: str) -> bool:
        try:
            client = self._get_trading_client()
            from uuid import UUID
            client.cancel_order_by_id(UUID(broker_order_id))
            return True
        except Exception as e:
            logger.error(f"Alpaca cancel_order error: {e}")
            return False

    def get_positions(self) -> list[PositionData]:
        try:
            client = self._get_trading_client()
            positions = client.get_all_positions()
            result = []
            for p in positions:
                result.append(PositionData(
                    ticker=p.symbol,
                    side="long" if float(p.qty) > 0 else "short",
                    quantity=abs(float(p.qty)),
                    avg_entry=float(p.avg_entry_price),
                    current_price=float(p.current_price),
                    unrealized_pl=float(p.unrealized_pl),
                    unrealized_pl_pct=float(p.unrealized_plpc) * 100,
                    market_value=float(p.market_value),
                ))
            return result
        except Exception as e:
            logger.error(f"Alpaca get_positions error: {e}")
            return []

    def get_account(self) -> AccountSummary:
        try:
            client = self._get_trading_client()
            acct = client.get_account()
            equity = float(acct.equity)
            portfolio_value = float(acct.portfolio_value)
            last_equity = float(acct.last_equity)
            daily_pl = equity - last_equity
            daily_pl_pct = (daily_pl / last_equity * 100) if last_equity > 0 else 0.0

            return AccountSummary(
                equity=equity,
                cash=float(acct.cash),
                buying_power=float(acct.buying_power),
                portfolio_value=portfolio_value,
                daily_pl=daily_pl,
                daily_pl_pct=daily_pl_pct,
            )
        except Exception as e:
            logger.error(f"Alpaca get_account error: {e}")
            return AccountSummary(equity=0, cash=0, buying_power=0, portfolio_value=0, daily_pl=0, daily_pl_pct=0)

    def get_order_status(self, broker_order_id: str) -> BrokerOrderResult:
        try:
            from uuid import UUID
            client = self._get_trading_client()
            order = client.get_order_by_id(UUID(broker_order_id))
            filled_price = float(order.filled_avg_price) if order.filled_avg_price else None
            filled_qty = float(order.filled_qty) if order.filled_qty else None
            return BrokerOrderResult(
                success=True,
                broker_order_id=str(order.id),
                status=str(order.status),
                filled_price=filled_price,
                filled_qty=filled_qty,
                raw_response={"id": str(order.id), "status": str(order.status)},
            )
        except Exception as e:
            logger.error(f"Alpaca get_order_status error: {e}")
            return BrokerOrderResult(success=False, error_message=str(e))

    def get_bars(self, ticker: str, timeframe: str = "1Day", start: str = None, end: str = None, limit: int = 300):
        """Fetch OHLCV bars from Alpaca. Returns list of dicts."""
        try:
            from alpaca.data.requests import StockBarsRequest
            from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
            from datetime import datetime, timedelta, timezone

            tf_map = {
                "1Min": TimeFrame.Minute,
                "5Min": TimeFrame(5, TimeFrameUnit.Minute),
                "15Min": TimeFrame(15, TimeFrameUnit.Minute),
                "1Hour": TimeFrame.Hour,
                "1Day": TimeFrame.Day,
            }
            tf = tf_map.get(timeframe, TimeFrame.Day)

            if start is None:
                start_dt = datetime.now(timezone.utc) - timedelta(days=365)
            else:
                start_dt = datetime.fromisoformat(start)

            request = StockBarsRequest(
                symbol_or_symbols=ticker,
                timeframe=tf,
                start=start_dt,
                end=datetime.fromisoformat(end) if end else None,
                limit=limit,
            )
            client = self._get_data_client()
            bars = client.get_stock_bars(request)
            result = []
            for bar in bars[ticker]:
                result.append({
                    "time": bar.timestamp,
                    "open": float(bar.open),
                    "high": float(bar.high),
                    "low": float(bar.low),
                    "close": float(bar.close),
                    "volume": int(bar.volume),
                    "vwap": float(bar.vwap) if bar.vwap else None,
                })
            return result
        except Exception as e:
            logger.error(f"Alpaca get_bars error for {ticker}: {e}")
            return []

    def test_connection(self) -> bool:
        try:
            acct = self.get_account()
            return acct.equity >= 0
        except Exception:
            return False


def get_alpaca_adapter() -> AlpacaAdapter:
    from ...config import settings
    return AlpacaAdapter(
        api_key=settings.alpaca_api_key,
        secret_key=settings.alpaca_secret_key,
        paper=settings.alpaca_paper,
        base_url=settings.alpaca_base_url,
    )
