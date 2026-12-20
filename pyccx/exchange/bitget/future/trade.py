"""Legacy Bitget V1 private operations are unavailable pending migration."""
from pyccx.exceptions import UnsupportedOperationError
from pyccx.interface.trade import Trade


class BitgetFutureTrade(Trade):
    def _unsupported(self, *args, **kwargs):
        raise UnsupportedOperationError("Bitget private operation requires API migration")

    set_hedge_mode = _unsupported
    get_balance = _unsupported
    get_leverage = _unsupported
    set_leverage = _unsupported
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
