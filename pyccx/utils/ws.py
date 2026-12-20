"""Single-worker websocket transport for replayable subscription messages."""

import logging
import random
import ssl
from threading import Event, Lock, Thread, current_thread
from time import monotonic
from urllib.parse import urlparse

import websocket

from pyccx.exceptions import PyCCXError

logger = logging.getLogger(__name__)


class Websocket:
    def __init__(
        self,
        url,
        on_message,
        socks5=None,
        heartbeat=False,
        on_connect=None,
        on_tick=None,
        reconnect_on=None,
    ):
        self._url = url
        self._heartbeat = heartbeat
        self._on_connect = on_connect
        self._on_tick = on_tick
        self._reconnect_on = reconnect_on
        self._on_message = on_message
        self._ssl_opt = {"cert_reqs": ssl.CERT_REQUIRED, "check_hostname": True}
        self._proxy_params = {}
        if socks5:
            proxy = urlparse(socks5)
            self._proxy_params = {
                "proxy_type": "socks5",
                "http_proxy_host": proxy.hostname,
                "http_proxy_port": proxy.port,
                "http_proxy_auth": (proxy.username, proxy.password),
            }
        self._ws = None
        self._messages = []
        self._lock = Lock()
        self._stop = Event()
        self._thread = Thread(target=self._run, name="pyccx-websocket")
        self._thread.start()

    def send(self, payload):
        with self._lock:
            if self._stop.is_set():
                raise RuntimeError("WebSocket closed")
            if payload not in self._messages:
                self._messages.append(payload)

    def _run(self):
        failures = 0
        while not self._stop.is_set() and failures < 5:
            try:
                self._ws = websocket.WebSocket(sslopt=self._ssl_opt)
                self._ws.settimeout(1)
                self._ws.connect(
                    self._url() if callable(self._url) else self._url, **self._proxy_params
                )
                if self._on_connect is not None:
                    self._on_connect(self._ws)
                sent = 0
                next_ping = monotonic() + 30
                awaiting_pong = False
                while not self._stop.is_set():
                    if self._on_tick is not None:
                        self._on_tick()
                    if self._heartbeat and monotonic() >= next_ping:
                        if awaiting_pong:
                            break
                        self._ws.send("ping")
                        awaiting_pong = True
                        next_ping = monotonic() + 30
                    with self._lock:
                        pending = self._messages[sent:]
                    for payload in pending:
                        self._ws.send(payload)
                        sent += 1
                    try:
                        message = self._ws.recv()
                    except websocket.WebSocketTimeoutException:
                        continue
                    if not message:
                        break
                    if self._reconnect_on is not None and self._reconnect_on(message):
                        break
                    if self._heartbeat and message == "pong":
                        awaiting_pong = False
                        continue
                    try:
                        self._on_message(message)
                    except Exception:
                        logger.error("WebSocket message callback failed")
            except (OSError, websocket.WebSocketException, PyCCXError):
                logger.warning("WebSocket connection failed")
            finally:
                if self._ws is not None:
                    self._ws.shutdown()
            failures += 1
            self._stop.wait(min(8, 2 ** (failures - 1)) + random.random())
        self._stop.set()

    def close(self):
        self._stop.set()
        if self._ws is not None:
            self._ws.shutdown()
        if current_thread() is not self._thread:
            self.join()

    def join(self):
        self._thread.join()
