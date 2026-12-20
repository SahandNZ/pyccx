"""Bitget Classic account operations (V2)."""

from decimal import Decimal

from pyccx.constant.hedge_mode import HedgeMode
from pyccx.constant.order_side import OrderSide
from pyccx.constant.order_status import OrderStatus
from pyccx.constant.order_type import OrderType
from pyccx.constant.position_side import PositionSide
from pyccx.constant.position_type import PositionType
from pyccx.exceptions import InvalidResponseError, UnsupportedOperationError
from pyccx.interface.trade import Trade
from pyccx.model.balance import Balance
from pyccx.model.order import Order
from pyccx.model.position import Position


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

    def _get_orders(self, endpoint, symbol=None):
        params = {"productType": "USDT-FUTURES", "limit": "100"}
        if symbol:
            params["symbol"] = symbol.replace("-", "")
        orders = []
        seen = set()
        for _ in range(100):
            page = self._https.get(endpoint, dict(params), sign=True)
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

    def get_open_orders(self, symbol=None):
        return self._get_orders("/api/v2/mix/order/orders-pending", symbol)

    def get_order_history(self, symbol=None):
        return self._get_orders("/api/v2/mix/order/orders-history", symbol)

    def modify_order(self, symbol, order_id, *, price, volume, new_client_oid):
        if not new_client_oid:
            raise ValueError("New client order identifier required")
        price, volume = Decimal(str(price)), Decimal(str(volume))
        if any(not value.is_finite() or value <= 0 for value in (price, volume)):
            raise ValueError("Invalid price or quantity")
        return self._https.post(
            "/api/v2/mix/order/modify-order",
            {
                "symbol": symbol.replace("-", ""),
                "productType": "USDT-FUTURES",
                "orderId": str(order_id),
                "newPrice": format(price, "f"),
                "newSize": format(volume, "f"),
                "newClientOid": new_client_oid,
            },
            sign=True,
        )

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

    def get_account(self, symbol):
        return self._https.get(
            "/api/v2/mix/account/account",
            {
                "symbol": symbol.replace("-", ""),
                "productType": "USDT-FUTURES",
                "marginCoin": "USDT",
            },
            sign=True,
        )

    def get_leverage(self, symbol):
        account = self.get_account(symbol)
        if account["marginMode"] == "crossed":
            return int(account["crossedMarginLeverage"])
        if account["marginMode"] == "isolated":
            long = int(account["isolatedLongLever"])
            short = int(account["isolatedShortLever"])
            if long == short:
                return long
        raise UnsupportedOperationError(
            "Position-specific leverage cannot be represented as a single value"
        )

    def cancel_all_orders(self, symbol=None):
        if symbol is not None:
            raise UnsupportedOperationError(
                "Classic cancel-all is product-wide; omit symbol explicitly"
            )
        result = self._https.post(
            "/api/v2/mix/order/cancel-all-orders",
            {"productType": "USDT-FUTURES", "marginCoin": "USDT"},
            sign=True,
        )
        return not bool(result["failureList"])

    def set_stop_market_order(
        self,
        symbol,
        side,
        volume,
        stop_price,
        *,
        margin_mode=None,
        trigger_type="fill_price",
        client_oid=None,
        reduce_only=False,
    ):
        if margin_mode not in ("isolated", "crossed"):
            raise ValueError("Explicit margin_mode required")
        if side not in (OrderSide.BUY, OrderSide.SELL) or trigger_type not in (
            "fill_price",
            "mark_price",
        ):
            raise ValueError("Invalid side or trigger type")
        quantity, trigger = Decimal(str(volume)), Decimal(str(stop_price))
        if any(not value.is_finite() or value <= 0 for value in (quantity, trigger)):
            raise ValueError("Quantity and trigger price must be positive")
        params = {
            "planType": "normal_plan",
            "symbol": symbol.replace("-", ""),
            "productType": "USDT-FUTURES",
            "marginMode": margin_mode,
            "marginCoin": "USDT",
            "size": format(quantity, "f"),
            "side": "buy" if side == OrderSide.BUY else "sell",
            "triggerPrice": format(trigger, "f"),
            "triggerType": trigger_type,
            "orderType": "market",
            "reduceOnly": "yes" if reduce_only else "no",
        }
        if client_oid:
            params["clientOid"] = client_oid
        response = self._https.post("/api/v2/mix/order/place-plan-order", params, sign=True)
        return str(response["orderId"])

    def cancel_plan_order(self, symbol, order_id):
        result = self._https.post(
            "/api/v2/mix/order/cancel-plan-order",
            {
                "symbol": symbol.replace("-", ""),
                "productType": "USDT-FUTURES",
                "marginCoin": "USDT",
                "planType": "normal_plan",
                "orderIdList": [{"orderId": str(order_id)}],
            },
            sign=True,
        )
        return not result["failureList"] and any(
            str(row["orderId"]) == str(order_id) for row in result["successList"]
        )

    def get_open_positions(self, symbol=None):
        params = {"productType": "USDT-FUTURES", "marginCoin": "USDT"}
        endpoint = "/api/v2/mix/position/all-position"
        if symbol is not None:
            params["symbol"] = symbol.replace("-", "")
            endpoint = "/api/v2/mix/position/single-position"
        rows = self._https.get(endpoint, params, sign=True)
        positions = []
        for row in rows:
            item = Position()
            item.symbol = row["symbol"].upper().removesuffix("USDT") + "-USDT"
            item.side = {"long": PositionSide.LONG, "short": PositionSide.SHORT}[row["holdSide"]]
            item.type = {"isolated": PositionType.ISOLATED, "crossed": PositionType.CROSS}[
                row["marginMode"]
            ]
            item.volume = Decimal(row["total"])
            item.margin = Decimal(row["marginSize"])
            item.entry_price = Decimal(row["openPriceAvg"])
            item.profit = Decimal(row["unrealizedPL"])
            item.liquidation_price = Decimal(row["liquidationPrice"])
            item.leverage = int(row["leverage"])
            if item.volume > 0:
                positions.append(item)
        return positions

    def get_open_position(self, symbol):
        positions = self.get_open_positions(symbol)
        if len(positions) > 1:
            raise UnsupportedOperationError("Multiple positions; use get_open_positions")
        return positions[0] if positions else None

    def set_margin_mode(self, symbol, margin_mode):
        if margin_mode not in ("isolated", "crossed"):
            raise ValueError("Invalid margin mode")
        result = self._https.post(
            "/api/v2/mix/account/set-margin-mode",
            {
                "symbol": symbol.replace("-", ""),
                "productType": "USDT-FUTURES",
                "marginCoin": "USDT",
                "marginMode": margin_mode,
            },
            sign=True,
        )
        return result["marginMode"]

    def get_plan_orders(self, symbol, *, history=False, plan_type="normal_plan", cursor=None):
        """Return a raw conditional-order page, including its pagination cursor."""
        if plan_type not in ("normal_plan", "track_plan", "profit_loss"):
            raise ValueError("Invalid plan type")
        params = {
            "symbol": symbol.replace("-", ""),
            "productType": "USDT-FUTURES",
            "planType": plan_type,
            "limit": "100",
        }
        if cursor:
            params["idLessThan"] = cursor
        endpoint = (
            "/api/v2/mix/order/orders-plan-history"
            if history
            else "/api/v2/mix/order/orders-plan-pending"
        )
        return self._https.get(endpoint, params, sign=True)
