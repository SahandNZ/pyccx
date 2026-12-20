import json
from typing import Any, Callable, Dict

from pyccx.interface.wss import WssClient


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
