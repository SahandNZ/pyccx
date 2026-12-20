"""Single-worker websocket transport for replayable subscription messages."""

import logging
import random
import ssl
from threading import Event, Lock, Thread, current_thread
from urllib.parse import urlparse

import websocket

logger = logging.getLogger(__name__)


class Websocket:
    def __init__(self, url, on_message, socks5=None):
        self._url = url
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
                self._ws.connect(self._url, **self._proxy_params)
                sent = 0
                while not self._stop.is_set():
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
                    try:
                        self._on_message(message)
                    except Exception:
                        logger.error("WebSocket message callback failed")
            except (OSError, websocket.WebSocketException):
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
