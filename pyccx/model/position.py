from decimal import Decimal
from typing import Dict

from pyccx.constant.position_side import PositionSide
from pyccx.constant.position_type import PositionType


class Position:
    def __init__(self):
        self.symbol: str = None
        self.side: PositionSide = None
        self.type: PositionType = None
        self.margin: Decimal = None
        self.volume: Decimal = None
        self.entry_price: Decimal = None
        self.profit: Decimal = None
        self.leverage: int = None
        self.liquidation_price: Decimal = None

    @staticmethod
    def from_binance(data: Dict):
        instance = Position()

        instance.symbol = data["symbol"]
        instance.side = (Decimal(data["positionAmt"]) > 0) - (Decimal(data["positionAmt"]) < 0)
        instance.type = data["marginType"]
        instance.margin = None
        instance.volume = abs(Decimal(str(data["positionAmt"])))
        instance.entry_price = Decimal(str(data["entryPrice"]))
        instance.profit = Decimal(str(data["unRealizedProfit"]))
        instance.leverage = int(data["leverage"])
        instance.liquidation_price = Decimal(str(data["liquidationPrice"]))

        return instance

    @staticmethod
    def from_bitget(data: Dict):
        if 0 == len(data):
            return None
        elif 1 == len(data):
            data = data[0]
        else:
            data = (
                data[0] if float(data[1]["available"]) <= float(data[0]["available"]) else data[1]
            )

        instance = Position()

        instance.symbol = data["symbol"]
        instance.side = data["holdSide"]
        instance.type = data["marginMode"]
        instance.margin = Decimal(str(data["margin"]))
        instance.volume = Decimal(str(data["available"]))
        instance.entry_price = (
            Decimal(str(data["averageOpenPrice"])) if data["averageOpenPrice"] is not None else None
        )
        instance.profit = (
            Decimal(str(data["unrealizedPL"])) if data["averageOpenPrice"] is not None else None
        )
        instance.leverage = int(data["leverage"])
        instance.liquidation_price = (
            Decimal(str(data["liquidationPrice"])) if data["averageOpenPrice"] is not None else None
        )

        return instance
