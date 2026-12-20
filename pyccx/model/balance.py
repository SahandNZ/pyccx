from decimal import Decimal
from typing import Dict


class Balance:
    def __init__(self):
        self.asset: str = None
        self.total: Decimal = None
        self.available: Decimal = None
        self.frozen: Decimal = None

    @staticmethod
    def from_binance(data: Dict):
        instance = Balance()

        instance.asset = data["asset"]
        instance.total = Decimal(str(data["balance"]))
        instance.available = Decimal(str(data["availableBalance"]))

        return instance

    @staticmethod
    def from_bitget(data: Dict):
        instance = Balance()

        instance.asset = data["marginCoin"]
        instance.available = Decimal(str(data["available"]))
        instance.frozen = Decimal(str(data["locked"]))

        return instance

    @staticmethod
    def from_mexc(data: Dict):
        instance = Balance()

        instance.asset = data["currency"]
        instance.available = Decimal(str(data["availableBalance"]))
        instance.frozen = Decimal(str(data["frozenBalance"]))
        instance.margin = Decimal(str(data["positionMargin"]))

        return instance
