import ssl
from unittest.mock import Mock

import pytest
import requests

from pyccx.exceptions import RequestTimeoutError
from pyccx.exchange.binance.future.https import BinanceFutureHttpsClient
from pyccx.interface.exchange import Exchange
from pyccx.utils.ws import Websocket


def test_timeout_and_retry(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda _: None)
    with BinanceFutureHttpsClient("dummy", "secret") as client:
        client.session.request = Mock(side_effect=requests.Timeout)
        with pytest.raises(RequestTimeoutError):
            client.get("/public")
        assert client.session.request.call_count == 3
        assert client.session.request.call_args.kwargs["timeout"] == (5, 30)
        client.session.request.reset_mock()
        with pytest.raises(RequestTimeoutError):
            client.post("/order", sign=True)
        assert client.session.request.call_count == 1


def test_tls_and_shutdown(monkeypatch):
    socket = Mock()
    socket.connect.side_effect = OSError
    monkeypatch.setattr("websocket.WebSocket", socket)
    ws = Websocket("wss://example.invalid", Mock())
    ws.close()
    assert ws._ssl_opt["cert_reqs"] == ssl.CERT_REQUIRED
    assert ws._ssl_opt["check_hostname"]
    assert not ws._thread.is_alive()


def test_credentials():
    with Exchange("binance", api_key="dummy", secret_key="secret") as exchange:
        assert exchange._https._key == "dummy"
        headers, params, _ = exchange._https.prepare("GET", "/public", {}, False)
        assert not headers and not params


def test_configurable_timeout_and_signature():
    from pyccx.exceptions import ConfigurationError

    with pytest.raises(ConfigurationError):
        Exchange("binance", timeout=(0, 5))
    with Exchange("binance", api_key="dummy", secret_key="dummy", timeout=(2, 7)) as exchange:
        assert exchange._https.timeout == (2, 7)
        _, params, _ = exchange._https.prepare(
            "GET", "/x", {"signature": "stale", "ignored": None}, True
        )
        assert "ignored" not in params
        assert params["signature"] != "stale"
