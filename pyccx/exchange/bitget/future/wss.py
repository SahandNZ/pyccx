"""Bitget streaming is currently unavailable."""

from pyccx.exceptions import UnsupportedOperationError
from pyccx.interface.wss import WssClient


class BitgetFutureWssClient(WssClient):
    def __init__(self, key=None, secret_key=None, passphrase=None, proxies=None):
        super().__init__("wss://ws.bitget.com/v2/ws/public", key, secret_key, proxies)

    def _on_message(self, message):
        raise UnsupportedOperationError("Bitget streaming unavailable")

    def subscribe_stream(self, stream, on_message):
        raise UnsupportedOperationError("Bitget streaming unavailable")
