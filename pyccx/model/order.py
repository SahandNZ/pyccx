from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict

from pyccx.constant.order_side import OrderSide
from pyccx.constant.order_status import OrderStatus
from pyccx.constant.order_type import OrderType


class Order:
    def __init__(self):
        self.id: str = None
        self.symbol: str = None
        self.timestamp: int = None
        self.datetime: datetime = None
        self.type: OrderType = None
        self.status: OrderStatus = None
        self.side: OrderSide = None
        self.volume: Decimal = None
        self.price: Decimal = None
        self.stop_price: Decimal = None

    @staticmethod
    def from_binance(data: Dict):
        instance = Order()

        instance.id = data["orderId"]
        instance.symbol = data["symbol"]
        instance.datetime = datetime.fromtimestamp(int(data["time"]) / 1000, timezone.utc)
        instance.timestamp = int(int(data["time"]) / 1000)
        instance.type = data["type"]
        instance.status = data["status"]
        instance.side = data["side"]
        instance.volume = Decimal(str(data["origQty"]))
        instance.price = Decimal(str(data["price"]))

        return instance

    @staticmethod
    def from_bitget(data: Dict):
        instance = Order()

        instance.id = data["orderId"]
        instance.symbol = data["symbol"]
        instance.datetime = datetime.fromtimestamp(int(data["cTime"]) / 1000, timezone.utc)
        instance.timestamp = int(int(data["cTime"]) / 1000)
        instance.type = data["orderType"]
        instance.status = data["state"]
        instance.side = data["side"]
        instance.volume = Decimal(str(data["size"]))
        instance.price = Decimal(str(data["price"]))

        return instance

    @staticmethod
    def from_mex(data: Dict):
        instance = Order()

        instance.id = str(data["orderId"])
        instance.symbol = int(data["symbol"])
        instance.timestamp = instance.datetime.timestamp()
        instance.datetime = datetime.strptime(data["createTime"], "")
        instance.type = int(data["orderType"])
        instance.status = int(data["state"])
        instance.side = int(data["side"])
        instance.volume = Decimal(str(data["volume"]))
        instance.price = Decimal(str(data["price"]))

        return instance
