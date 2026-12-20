import json
from time import monotonic
from typing import Any, Callable, Dict
from urllib.parse import urlencode

from pyccx.exceptions import AuthenticationError, InvalidResponseError
from pyccx.interface.wss import WssClient
from pyccx.utils.ws import Websocket


class BinanceFutureWssClient(WssClient):
    def __init__(self, key: str = None, secret_key: str = None, proxies: Dict[str, str] = None):
        super().__init__(
            base_url="wss://fstream.binance.com/market/stream",
            key=key,
            secret_key=secret_key,
            proxies=proxies,
        )

        self._stream_to_on_message: Dict[str, Callable[[str], Any]] = {}

    def _on_message(self, message: str):
        message_dict = json.loads(message)
        if isinstance(message_dict, dict) and "stream" in message_dict:
            with self._connection_lock:
                callback = self._stream_to_on_message.get(message_dict["stream"])
            if callback is not None:
                callback(message_dict["data"])

    def subscribe_stream(self, stream: str, on_message: Callable[[Dict], Any]):
        with self._connection_lock:
            if self._closed:
                raise RuntimeError("WebSocket client closed")
            if stream in self._stream_to_on_message:
                self._stream_to_on_message[stream] = on_message
                return
            stream_id = len(self._stream_to_on_message)
            payload_dict = {"method": "SUBSCRIBE", "params": [stream], "id": stream_id}
            payload = json.dumps(payload_dict)

            self._send(payload)
            self._stream_to_on_message[stream] = on_message

    def subscribe_private(self, channel, on_message, *, https):
        """Stream raw Binance account/order updates with listen-key renewal."""
        if channel not in ("orders", "positions", "account"):
            raise ValueError("Unsupported private channel")
        if not self._key:
            raise AuthenticationError("API key required")
        event_type = "ORDER_TRADE_UPDATE" if channel == "orders" else "ACCOUNT_UPDATE"
        renew_at = 0

        def connect_url():
            nonlocal renew_at
            key = https.listen_key("POST").get("listenKey")
            if not key:
                raise InvalidResponseError("Missing listen key")
            renew_at = monotonic() + 1800
            query = urlencode({"listenKey": key, "events": event_type})
            return "wss://fstream.binance.com/private/ws?" + query

        def renew():
            nonlocal renew_at
            if monotonic() >= renew_at:
                https.listen_key("PUT")
                renew_at = monotonic() + 1800

        def dispatch(message):
            payload = json.loads(message)
            if payload.get("e") == event_type:
                on_message(payload)

        def expired(message):
            try:
                return json.loads(message).get("e") == "listenKeyExpired"
            except (ValueError, AttributeError):
                return False

        with self._connection_lock:
            if self._closed:
                raise RuntimeError("WebSocket client closed")
            connection = Websocket(
                connect_url,
                dispatch,
                socks5=self._proxies.get("socks5"),
                on_tick=renew,
                reconnect_on=expired,
            )
            self._connections.append(connection)
            return connection
