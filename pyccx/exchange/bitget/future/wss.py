"""Bitget V3 public candlestick subscriptions."""

import json
import logging

from pyccx.interface.wss import WssClient

logger = logging.getLogger(__name__)


class BitgetFutureWssClient(WssClient):
    def __init__(self, key=None, secret_key=None, passphrase=None, proxies=None):
        super().__init__("wss://ws.bitget.com/v3/ws/public", key, secret_key, proxies)
        self._heartbeat = True
        self._subscriptions = {}

    def _on_message(self, message):
        payload = json.loads(message)
        if payload.get("event") == "error":
            logger.warning("Bitget subscription rejected")
            return
        arg = payload.get("arg", {})
        key = (arg.get("symbol"), arg.get("interval"))
        with self._connection_lock:
            callback = self._subscriptions.get(key)
        if callback is not None:
            for row in payload.get("data", []):
                callback(row)

    def subscribe_stream(self, stream, on_message):
        symbol, interval = stream
        key = (symbol, interval)
        with self._connection_lock:
            if self._closed:
                raise RuntimeError("WebSocket client closed")
            if key not in self._subscriptions:
                self._send(
                    json.dumps(
                        {
                            "op": "subscribe",
                            "args": [
                                {
                                    "instType": "usdt-futures",
                                    "topic": "kline",
                                    "symbol": symbol,
                                    "interval": interval,
                                }
                            ],
                        }
                    )
                )
            self._subscriptions[key] = on_message
