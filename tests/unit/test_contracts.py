import base64
import hashlib
import hmac
from unittest.mock import Mock

import pytest
import requests

from pyccx.exceptions import AuthenticationError, InvalidResponseError, NetworkError, RateLimitError
from pyccx.exchange.binance.future.https import BinanceFutureHttpsClient
from pyccx.exchange.bitget.future.https import BitgetFutureHttpsClient
from pyccx.interface.exchange import Exchange


@pytest.mark.parametrize(
    "kind,options",
    [
        ("STOP", {"trigger_price": 10, "price": 11}),
        ("TAKE_PROFIT", {"trigger_price": 10, "price": 11}),
        ("TAKE_PROFIT_MARKET", {"trigger_price": 10}),
        ("TRAILING_STOP_MARKET", {"callback_rate": 1, "activate_price": 10}),
    ],
)
def test_algo_types(kind, options):
    with Exchange("binance") as exchange:
        exchange._https.post = Mock(return_value={"algoId": 1})
        exchange._https.get = Mock(return_value=[])
        trade = exchange.future.trade
        assert trade.set_algo_order("BTC-USDT", 1, kind, 1, **options) == "1"
        assert exchange._https.post.call_args.args[1]["type"] == kind
        assert trade.get_open_algo_orders("BTC-USDT") == []
        assert trade.get_algo_history("BTC-USDT") == []


def test_signatures():
    with BinanceFutureHttpsClient("dummy", "secret") as client:
        assert (
            client.sign("GET", "/x", {"symbol": "BTCUSDT", "timestamp": 12}, 12)
            == hmac.new(b"secret", b"symbol=BTCUSDT&timestamp=12", hashlib.sha256).hexdigest()
        )
    with BitgetFutureHttpsClient("dummy", "secret", "pass") as client:
        assert (
            client.sign("GET", "/x", {"symbol": "BTCUSDT"}, 12)
            == base64.b64encode(
                hmac.new(b"secret", b"12GET/x?symbol=BTCUSDT", hashlib.sha256).digest()
            ).decode()
        )


@pytest.mark.parametrize(
    "status,body,error", [(429, "{}", RateLimitError), (200, "no", InvalidResponseError)]
)
def test_http_error(status, body, error):
    with BinanceFutureHttpsClient() as client:
        response = requests.Response()
        response.status_code = status
        response._content = body.encode()
        client.session.request = Mock(return_value=response)
        with pytest.raises(error):
            client.get("/x")


def test_missing_credentials_and_network_redaction():
    with BinanceFutureHttpsClient() as client:
        with pytest.raises(AuthenticationError):
            client.get("/x", sign=True)
        client.session.request = Mock(side_effect=requests.ConnectionError("secret-value"))
        with pytest.raises(NetworkError) as err:
            client.post("/x")
        assert "secret-value" not in str(err.value)


def test_algo_close_position():
    with Exchange("binance") as exchange:
        trade = exchange.future.trade
        exchange._https.post = Mock(return_value={"algoId": 7})
        assert (
            trade.set_algo_order(
                "BTC-USDT",
                -1,
                "STOP_MARKET",
                None,
                trigger_price=100,
                close_position=True,
                position_side="LONG",
            )
            == "7"
        )
        params = exchange._https.post.call_args.args[1]
        assert params["closePosition"] == "true"
        assert "quantity" not in params
        with pytest.raises(ValueError):
            trade.set_algo_order(
                "BTC-USDT",
                1,
                "STOP_MARKET",
                None,
                trigger_price=100,
                close_position=True,
                position_side="LONG",
            )
