from typing import Dict

from pyccx.exceptions import ConfigurationError, UnsupportedOperationError
from pyccx.interface.future import Future
from pyccx.interface.spot import Spot
from pyccx.interface.wallet import Wallet
from pyccx.utils import call_with_dict, import_class


class Exchange:
    def __init__(
        self,
        exchange: str,
        api_key: str = None,
        secret_key: str = None,
        passphrase: str = None,
        proxies: Dict[str, str] = None,
        timeout=(5, 30),
    ):
        if exchange not in ("binance", "bitget"):
            raise ConfigurationError("Unknown exchange")
        self.__exchange: str = exchange

        # import classes
        https_cls = import_class(module=f"pyccx.exchange.{exchange}.future.https")
        wss_cls = import_class(module=f"pyccx.exchange.{exchange}.future.wss")
        market_cls = import_class(module=f"pyccx.exchange.{exchange}.future.market")
        trade_cls = import_class(module=f"pyccx.exchange.{exchange}.future.trade")

        # create protocol instances
        proxies = proxies or {}
        params = {
            "key": api_key,
            "secret_key": secret_key,
            "passphrase": passphrase,
            "proxies": proxies,
            "timeout": timeout,
        }
        https = call_with_dict(https_cls, params)
        wss = call_with_dict(wss_cls, params)

        # TODO create wallet and spot instances
        self.__wallet: Wallet = None
        self.__spot: Spot = None

        self._https = https
        self._wss = wss

        # create future instance
        future_market = market_cls(https, wss)
        future_trade = trade_cls(https, wss)
        self.__future: Future = Future(market=future_market, trade=future_trade)

    @staticmethod
    def from_dict(dct: Dict):
        return call_with_dict(Exchange, dct)

    @property
    def exchange(self) -> str:
        return self.__exchange

    @property
    def wallet(self) -> Wallet:
        raise UnsupportedOperationError("Wallet is unavailable")

    @property
    def spot(self) -> Spot:
        raise UnsupportedOperationError("Spot is unavailable")

    @property
    def future(self) -> Future:
        return self.__future

    def subscribe_private(self, channel, on_message):
        subscribe = getattr(self._wss, "subscribe_private", None)
        if subscribe is None:
            raise UnsupportedOperationError("Private streaming unavailable")
        if self.exchange == "binance":
            return subscribe(channel, on_message, https=self._https)
        return subscribe(channel, on_message)

    def close(self):
        self._wss.close()
        self._https.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
