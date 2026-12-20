"""Bitget Classic account operations (V2)."""

from decimal import Decimal

from pyccx.constant.hedge_mode import HedgeMode
from pyccx.exceptions import InvalidResponseError, UnsupportedOperationError
from pyccx.interface.trade import Trade
from pyccx.model.balance import Balance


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

    get_leverage = _unsupported
    get_order = _unsupported
    get_open_orders = _unsupported
    set_order = _unsupported
    set_market_order = _unsupported
    set_limit_order = _unsupported
    set_stop_market_order = _unsupported
    cancel_order = _unsupported
    cancel_all_orders = _unsupported
    get_open_position = _unsupported
    get_open_positions = _unsupported
