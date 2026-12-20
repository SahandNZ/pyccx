"""Bitget Classic account operations (V2)."""

from decimal import Decimal

from pyccx.constant.hedge_mode import HedgeMode
from pyccx.constant.order_side import OrderSide
from pyccx.constant.order_status import OrderStatus
from pyccx.constant.order_type import OrderType
from pyccx.exceptions import InvalidResponseError, UnsupportedOperationError
from pyccx.interface.trade import Trade
from pyccx.model.balance import Balance
from pyccx.model.order import Order


class BitgetFutureTrade(Trade):
    def _unsupported(self, *args, **kwargs):
        raise UnsupportedOperationError("Bitget operation requires further API contract validation")

    def get_balance(self):
        rows = self._https.get(
            "/api/v2/mix/account/accounts", {"productType": "USDT-FUTURES"}, sign=True
        )
        for row in rows:
            if row["marginCoin"] == "USDT":
                balance = Balance.from_bitget(row)
                balance.total = Decimal(row["accountEquity"])
                return balance
        raise InvalidResponseError("USDT balance unavailable")

    def set_leverage(self, symbol, leverage):
        if not isinstance(leverage, int) or isinstance(leverage, bool) or leverage <= 0:
            raise ValueError("Leverage must be a positive integer")
        self._https.post(
            "/api/v2/mix/account/set-leverage",
            {
                "symbol": symbol.replace("-", ""),
                "productType": "USDT-FUTURES",
                "marginCoin": "USDT",
                "leverage": str(leverage),
            },
            sign=True,
        )
        return True

    def set_hedge_mode(self, hedge_mode):
        modes = {HedgeMode.ONE_WAY: "one_way_mode", HedgeMode.TWO_WAY: "hedge_mode"}
        if hedge_mode not in modes:
            raise ValueError("Invalid position mode")
        self._https.post(
            "/api/v2/mix/account/set-position-mode",
            {
                "productType": "USDT-FUTURES",
                "posMode": modes[hedge_mode],
            },
            sign=True,
        )
        return hedge_mode

    def _order(self, row):
        order = Order.from_bitget({**row, "state": row.get("state", row.get("status"))})
        order.symbol = order.symbol.upper().removesuffix("USDT") + "-USDT"
        order.side = {"buy": OrderSide.BUY, "sell": OrderSide.SELL}[order.side]
        order.type = {"limit": OrderType.LIMIT, "market": OrderType.MARKET}[order.type]
        order.status = {
            "live": OrderStatus.OPEN,
            "partially_filled": OrderStatus.PARTIALLY_FILLED,
            "filled": OrderStatus.FILLED,
            "canceled": OrderStatus.CANCELED,
        }[order.status]
        return order

    def get_order(self, symbol, order_id):
        row = self._https.get(
            "/api/v2/mix/order/detail",
            {
                "symbol": symbol.replace("-", ""),
                "productType": "USDT-FUTURES",
                "orderId": str(order_id),
            },
            sign=True,
        )
        return self._order(row)

    def get_open_orders(self, symbol=None):
        params = {"productType": "USDT-FUTURES", "limit": "100"}
        if symbol:
            params["symbol"] = symbol.replace("-", "")
        orders = []
        seen = set()
        for _ in range(100):
            page = self._https.get("/api/v2/mix/order/orders-pending", dict(params), sign=True)
            rows = page["entrustedList"] or []
            orders.extend(self._order(row) for row in rows)
            if len(rows) < 100:
                return orders
            cursor = page.get("endId")
            if not cursor or cursor in seen:
                raise InvalidResponseError("Invalid order pagination cursor")
            seen.add(cursor)
            params["idLessThan"] = cursor
        raise InvalidResponseError("Order pagination limit exceeded")

    def set_order(
        self,
        symbol,
        side,
        type,
        volume,
        price=None,
        take_profit_price=None,
        stop_loss_price=None,
        *,
        margin_mode=None,
        client_oid=None,
    ):
        if margin_mode not in ("isolated", "crossed"):
            raise ValueError("Explicit margin_mode required")
        if side not in (OrderSide.BUY, OrderSide.SELL) or type not in (
            OrderType.LIMIT,
            OrderType.MARKET,
        ):
            raise ValueError("Invalid side or order type")
        if take_profit_price is not None or stop_loss_price is not None:
            raise UnsupportedOperationError("Preset conditional orders unavailable")
        quantity = Decimal(str(volume))
        if not quantity.is_finite() or quantity <= 0:
            raise ValueError("Invalid quantity")
        params = {
            "symbol": symbol.replace("-", ""),
            "productType": "USDT-FUTURES",
            "marginCoin": "USDT",
            "marginMode": margin_mode,
            "side": "buy" if side == OrderSide.BUY else "sell",
            "orderType": "limit" if type == OrderType.LIMIT else "market",
            "size": format(quantity, "f"),
        }
        if type == OrderType.LIMIT:
            number = Decimal(str(price))
            if not number.is_finite() or number <= 0:
                raise ValueError("Invalid price")
            params.update(price=format(number, "f"), force="gtc")
        elif price is not None:
            raise ValueError("Market order cannot specify price")
        if client_oid:
            params["clientOid"] = client_oid
        return str(self._https.post("/api/v2/mix/order/place-order", params, sign=True)["orderId"])

    def set_market_order(self, symbol, side, volume, **kwargs):
        return self.set_order(symbol, side, OrderType.MARKET, volume, **kwargs)

    def set_limit_order(self, symbol, side, volume, price, **kwargs):
        return self.set_order(symbol, side, OrderType.LIMIT, volume, price, **kwargs)

    def cancel_order(self, symbol, order_id):
        response = self._https.post(
            "/api/v2/mix/order/cancel-order",
            {
                "symbol": symbol.replace("-", ""),
                "productType": "USDT-FUTURES",
                "orderId": str(order_id),
            },
            sign=True,
        )
        return str(response["orderId"]) == str(order_id)

    get_leverage = _unsupported
    set_stop_market_order = _unsupported
    cancel_all_orders = _unsupported
    get_open_position = _unsupported
    get_open_positions = _unsupported
