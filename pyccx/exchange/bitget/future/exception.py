from pyccx.exceptions import ExchangeAPIError


class BitgetFutureHttpsException(ExchangeAPIError):
    pass


class BitgetFutureWsException(Exception):
    pass
