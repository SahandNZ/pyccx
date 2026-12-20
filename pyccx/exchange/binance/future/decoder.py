from pyccx.constant.order_side import OrderSide
from pyccx.constant.order_status import OrderStatus
from pyccx.constant.order_type import OrderType
from pyccx.constant.position_side import PositionSide


def symbol_decoder(symbol: str) -> str:
    return symbol.replace("USDT", "-USDT")


def order_side_decoder(order_side: str) -> int:
    return {"BUY": OrderSide.BUY, "SELL": OrderSide.SELL}[order_side]


def order_type_decoder(order_type: str) -> int:
    return {"LIMIT": OrderType.LIMIT, "MARKET": OrderType.MARKET}[order_type]


def order_status_decoder(order_status: str) -> int:
    if "NEW" == order_status:
        return OrderStatus.OPEN
    elif "PARTIALLY_FILLED" == order_status:
        return OrderStatus.PARTIALLY_FILLED
    elif "FILLED" == order_status:
        return OrderStatus.FILLED
    elif order_status in ("CANCELED", "EXPIRED", "EXPIRED_IN_MATCH"):
        return OrderStatus.CANCELED
    raise ValueError("Unknown order status")


def position_side_decoder(position_side: str) -> int:
    return PositionSide.LONG if "LONG" == position_side else PositionSide.SHORT
