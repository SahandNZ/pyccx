from pyccx.exceptions import ExchangeAPIError


class BinanceFutureHttpsException(ExchangeAPIError):
    pass


class BinanceFutureWsException(Exception):
    pass
