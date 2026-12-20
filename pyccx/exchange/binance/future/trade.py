from typing import List

from pyccx.exchange.binance.future.decorator import *
from pyccx.interface.https import HttpsClient
from pyccx.interface.trade import Trade
from pyccx.interface.wss import WssClient
from pyccx.model.balance import Balance
from pyccx.model.order import Order
from pyccx.model.position import Position


class BinanceFutureTrade(Trade):
    def __init__(self, https: HttpsClient, wss: WssClient):
        super().__init__(https, wss)

    def get_balance(self) -> Balance:
        endpoint = "/fapi/v2/balance"
        response = self._https.get(endpoint=endpoint, sign=True)
        response = [item for item in response if "USDT" == item["asset"]][0]
        balance = Balance.from_binance(response)
        return balance

    @symbol_decorator
    def get_leverage(self, symbol: str) -> int:
        endpoint = "/fapi/v2/positionRisk"
        params = {"symbol": symbol}
        response = self._https.get(endpoint=endpoint, params=params, sign=True)
        leverage = response[0]["leverage"]
        return leverage

    @symbol_decorator
    def set_leverage(self, symbol: str, leverage: int) -> bool:
        endpoint = "/fapi/v1/leverage"
        params = {"symbol": symbol, "leverage": leverage}
        response = self._https.post(endpoint=endpoint, params=params, sign=True)
        leverage = response["leverage"]
        return leverage

    @symbol_decorator
    @order_side_decorator
    @order_type_decorator
    @order_status_decorator
    def get_order(self, symbol: str, order_id: str) -> Order:
        endpoint = "/fapi/v1/order"
        params = {"symbol": symbol, "orderId": order_id}
        response = self._https.get(endpoint=endpoint, params=params, sign=True)
        orders = Order.from_binance(response)
        return orders

    @symbol_decorator
    @order_side_decorator
    @order_type_decorator
    @order_status_decorator
    def get_open_orders(self, symbol: str) -> List[Order]:
        endpoint = "/fapi/v1/openOrders"
        params = {"symbol": symbol}
        response = self._https.get(endpoint=endpoint, params=params, sign=True)
        orders = [Order.from_binance(item) for item in response]
        return orders

    @symbol_decorator
    @order_side_decorator
    def set_market_order(self, symbol: str, side: OrderSide, volume: float) -> str:
        endpoint = "/fapi/v1/order"
        params = {"symbol": symbol, "side": side, "type": "MARKET", "quantity": volume}
        response = self._https.post(endpoint=endpoint, params=params, sign=True)
        order_id = response["orderId"]
        return order_id

    @symbol_decorator
    @order_side_decorator
    def set_limit_order(self, symbol: str, side: OrderSide, volume: float, price: float) -> str:
        endpoint = "/fapi/v1/order"
        params = {
            "symbol": symbol,
            "side": side,
            "type": "LIMIT",
            "quantity": volume,
            "price": price,
            "timeInForce": "GTC",
        }
        response = self._https.post(endpoint=endpoint, params=params, sign=True)
        order_id = response["orderId"]
        return order_id

    @symbol_decorator
    @order_side_decorator
    def set_stop_market_order(
        self, symbol: str, side: OrderSide, volume: float, stop_price: float
    ) -> str:
        from decimal import Decimal

        for value in (volume, stop_price):
            number = Decimal(str(value))
            if not number.is_finite() or number <= 0:
                raise ValueError("Quantity and trigger price must be positive")
        response = self._https.post(
            "/fapi/v1/algoOrder",
            {
                "algoType": "CONDITIONAL",
                "symbol": symbol,
                "side": side,
                "type": "STOP_MARKET",
                "quantity": format(Decimal(str(volume)), "f"),
                "triggerPrice": format(Decimal(str(stop_price)), "f"),
            },
            sign=True,
        )
        return str(response["algoId"])

    def get_algo_order(self, algo_id):
        return self._https.get("/fapi/v1/algoOrder", {"algoId": algo_id}, sign=True)

    def cancel_algo_order(self, algo_id):
        return self._https.delete("/fapi/v1/algoOrder", {"algoId": algo_id}, sign=True)

    @symbol_decorator
    def cancel_order(self, symbol: str, order_id: str) -> bool:
        endpoint = "/fapi/v1/order"
        params = {"symbol": symbol, "orderId": order_id}
        self._https.delete(endpoint=endpoint, params=params, sign=True)
        return True

    @symbol_decorator
    def cancel_all_orders(self, symbol: str) -> bool:
        endpoint = "/fapi/v1/allOpenOrders"
        params = {"symbol": symbol}
        self._https.delete(endpoint=endpoint, params=params, sign=True)
        return True

    @symbol_decorator
    def get_open_position(self, symbol: str) -> Position:
        endpoint = "/fapi/v2/positionRisk"
        params = {"symbol": symbol}
        response = self._https.get(endpoint=endpoint, params=params, sign=True)
        position = Position.from_binance(response[0])
        return position
