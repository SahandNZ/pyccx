from decimal import Decimal, InvalidOperation
from typing import List

from pyccx.exceptions import UnsupportedOperationError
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

    @staticmethod
    def _positive_amount(value):
        try:
            amount = Decimal(str(value))
        except InvalidOperation:
            raise ValueError("Invalid order amount") from None
        if not amount.is_finite() or amount <= 0:
            raise ValueError("Order amount must be positive and finite")
        return format(amount, "f")

    @symbol_decorator
    @order_side_decorator
    def set_market_order(self, symbol: str, side: OrderSide, volume: float) -> str:
        endpoint = "/fapi/v1/order"
        params = {
            "symbol": symbol,
            "side": side,
            "type": "MARKET",
            "quantity": self._positive_amount(volume),
        }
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
            "quantity": self._positive_amount(volume),
            "price": self._positive_amount(price),
            "timeInForce": "GTC",
        }
        response = self._https.post(endpoint=endpoint, params=params, sign=True)
        order_id = response["orderId"]
        return order_id

    def set_stop_market_order(self, symbol, side, volume, stop_price):
        return self.set_algo_order(symbol, side, "STOP_MARKET", volume, trigger_price=stop_price)

    @symbol_decorator
    @order_side_decorator
    def set_algo_order(
        self,
        symbol,
        side,
        order_type,
        volume,
        *,
        trigger_price=None,
        price=None,
        callback_rate=None,
        activate_price=None,
        position_side=None,
        reduce_only=False,
        close_position=False,
        client_algo_id=None,
    ):
        types = {"STOP", "STOP_MARKET", "TAKE_PROFIT", "TAKE_PROFIT_MARKET", "TRAILING_STOP_MARKET"}
        if order_type not in types:
            raise ValueError("Invalid algo type")
        if position_side not in (None, "BOTH", "LONG", "SHORT"):
            raise ValueError("Invalid position side")
        if reduce_only and position_side in ("LONG", "SHORT"):
            raise ValueError("Reduce-only cannot be combined with hedge mode")
        params = {"algoType": "CONDITIONAL", "symbol": symbol, "side": side, "type": order_type}
        for key, value in (
            ("quantity", volume),
            ("triggerPrice", trigger_price),
            ("price", price),
            ("callbackRate", callback_rate),
            ("activatePrice", activate_price),
        ):
            if value is not None:
                number = Decimal(str(value))
                if not number.is_finite() or number <= 0:
                    raise ValueError("Invalid algo numeric parameter")
                params[key] = format(number, "f")
        if close_position:
            if (
                order_type not in ("STOP_MARKET", "TAKE_PROFIT_MARKET")
                or volume is not None
                or reduce_only
            ):
                raise ValueError(
                    "Close-position requires a market conditional type without quantity or reduce-only"
                )
            if (position_side, side) in (("LONG", "BUY"), ("SHORT", "SELL")):
                raise ValueError("Close-position side conflicts with hedge position side")
            params["closePosition"] = "true"
        elif volume is None:
            raise ValueError("Quantity required")
        if order_type == "TRAILING_STOP_MARKET":
            if trigger_price is not None or price is not None or callback_rate is None:
                raise ValueError(
                    "Trailing orders require callback rate, without trigger or limit price"
                )
            if not Decimal("0.1") <= Decimal(str(callback_rate)) <= Decimal("10"):
                raise ValueError("Callback rate outside supported range")
        else:
            if trigger_price is None or callback_rate is not None or activate_price is not None:
                raise ValueError("Trigger price required; trailing parameters unavailable")
            if (order_type in ("STOP", "TAKE_PROFIT")) != (price is not None):
                raise ValueError("Limit price required only for limit conditional orders")
            if price is not None:
                params["timeInForce"] = "GTC"
        if position_side:
            params["positionSide"] = position_side
        if reduce_only:
            params["reduceOnly"] = "true"
        if client_algo_id:
            params["clientAlgoId"] = client_algo_id
        response = self._https.post("/fapi/v1/algoOrder", params, sign=True)
        return str(response["algoId"])

    @symbol_decorator
    def get_open_algo_orders(self, symbol):
        return self._https.get("/fapi/v1/openAlgoOrders", {"symbol": symbol}, sign=True)

    @symbol_decorator
    def get_algo_history(self, symbol):
        return self._https.get("/fapi/v1/allAlgoOrders", {"symbol": symbol}, sign=True)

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
        positions = [
            Position.from_binance(row) for row in response if Decimal(row["positionAmt"]) != 0
        ]
        if len(positions) > 1:
            raise UnsupportedOperationError(
                "Multiple open positions; explicit position side required"
            )
        return positions[0] if positions else None

    def set_hedge_mode(self, hedge_mode):
        if hedge_mode not in (1, 2):
            raise ValueError("Invalid position mode")
        self._https.post(
            "/fapi/v1/positionSide/dual",
            {
                "dualSidePosition": "true" if hedge_mode == 2 else "false",
            },
            sign=True,
        )
        return hedge_mode

    @symbol_decorator
    def set_margin_mode(self, symbol, margin_mode):
        modes = {"isolated": "ISOLATED", "crossed": "CROSSED"}
        if margin_mode not in modes:
            raise ValueError("Invalid margin mode")
        self._https.post(
            "/fapi/v1/marginType", {"symbol": symbol, "marginType": modes[margin_mode]}, sign=True
        )
        return margin_mode

    @symbol_decorator
    def cancel_all_algo_orders(self, symbol):
        return self._https.delete("/fapi/v1/algoOpenOrders", {"symbol": symbol}, sign=True)
