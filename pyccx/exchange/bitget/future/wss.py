"""Bitget V3 public candlestick subscriptions."""

import base64
import hashlib
import hmac
import json
import logging
from time import time

from pyccx.exceptions import AuthenticationError
from pyccx.interface.wss import WssClient
from pyccx.utils.ws import Websocket

logger = logging.getLogger(__name__)


class BitgetFutureWssClient(WssClient):
    def __init__(self, key=None, secret_key=None, passphrase=None, proxies=None):
        super().__init__("wss://ws.bitget.com/v3/ws/public", key, secret_key, proxies)
        self._heartbeat = True
        self._subscriptions = {}
        self._passphrase = passphrase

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

    def subscribe_private(self, channel, on_message):
        """Subscribe to raw Classic order or position events."""
        if channel not in ("orders", "positions"):
            raise ValueError("Unsupported private channel")
        if not (self._key and self._secret_key and self._passphrase):
            raise AuthenticationError("Private stream requires credentials")

        def authenticate(socket):
            timestamp = str(int(time() * 1000))
            content = (timestamp + "GET/user/verify").encode()
            signature = base64.b64encode(
                hmac.new(self._secret_key.encode(), content, hashlib.sha256).digest()
            ).decode()
            socket.send(
                json.dumps(
                    {
                        "op": "login",
                        "args": [
                            {
                                "apiKey": self._key,
                                "passphrase": self._passphrase,
                                "timestamp": timestamp,
                                "sign": signature,
                            }
                        ],
                    }
                )
            )
            try:
                reply = json.loads(socket.recv())
            except (ValueError, TypeError):
                raise AuthenticationError("Invalid login response") from None
            if reply.get("event") != "login" or str(reply.get("code")) != "0":
                raise AuthenticationError("Private stream login failed")
            socket.send(
                json.dumps(
                    {
                        "op": "subscribe",
                        "args": [
                            {
                                "instType": "USDT-FUTURES",
                                "channel": channel,
                                "instId": "default",
                            }
                        ],
                    }
                )
            )

        def dispatch(message):
            payload = json.loads(message)
            if payload.get("arg", {}).get("channel") == channel and "data" in payload:
                on_message(payload)

        with self._connection_lock:
            if self._closed:
                raise RuntimeError("WebSocket client closed")
            connection = Websocket(
                "wss://ws.bitget.com/v2/ws/private",
                dispatch,
                socks5=self._proxies.get("socks5"),
                heartbeat=True,
                on_connect=authenticate,
            )
            self._connections.append(connection)
            return connection
