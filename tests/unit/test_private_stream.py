import json
from unittest.mock import Mock

import pytest

from pyccx.exceptions import AuthenticationError
from pyccx.interface.exchange import Exchange


def test_bitget_private_auth_and_subscription(monkeypatch):
    socket = Mock()
    socket.recv.return_value = '{"event":"login","code":"0"}'
    factory = Mock(return_value=Mock())
    monkeypatch.setattr("pyccx.exchange.bitget.future.wss.Websocket", factory)
    monkeypatch.setattr("pyccx.exchange.bitget.future.wss.time", lambda: 123)
    with Exchange("bitget", api_key="dummy", secret_key="secret", passphrase="dummy") as exchange:
        callback = Mock()
        exchange.subscribe_private("orders", callback)
        authenticate = factory.call_args.kwargs["on_connect"]
        authenticate(socket)
        login, subscription = [json.loads(call.args[0]) for call in socket.send.call_args_list]
        assert login["args"][0]["timestamp"] == "123000"
        assert subscription["args"][0]["channel"] == "orders"
        event = {"arg": {"channel": "orders"}, "data": [{"orderId": "mock"}]}
        factory.call_args.args[1](json.dumps(event))
        callback.assert_called_once_with(event)
        socket.recv.return_value = '{"event":"error","code":"30005"}'
        with pytest.raises(AuthenticationError):
            authenticate(socket)
    factory.return_value.close.assert_called_once()


def test_private_requires_credentials():
    with Exchange("bitget") as exchange:
        with pytest.raises(AuthenticationError):
            exchange.subscribe_private("orders", Mock())


def test_binance_private_url_and_renewal(monkeypatch):
    factory = Mock(return_value=Mock())
    monkeypatch.setattr("pyccx.exchange.binance.future.wss.Websocket", factory)
    clock = Mock(return_value=0)
    monkeypatch.setattr("pyccx.exchange.binance.future.wss.monotonic", clock)
    with Exchange("binance", api_key="dummy") as exchange:
        exchange._https.listen_key = Mock(return_value={"listenKey": "dummy"})
        callback = Mock()
        exchange.subscribe_private("orders", callback)
        url, dispatch = factory.call_args.args
        assert (
            url()
            == "wss://fstream.binance.com/private/ws?listenKey=dummy&events=ORDER_TRADE_UPDATE"
        )
        assert factory.call_args.kwargs["reconnect_on"]('{"e":"listenKeyExpired"}')
        renew = factory.call_args.kwargs["on_tick"]
        clock.return_value = 1801
        renew()
        exchange._https.listen_key.assert_called_with("PUT")
        dispatch('{"e":"ORDER_TRADE_UPDATE","o":{}}')
        callback.assert_called_once_with({"e": "ORDER_TRADE_UPDATE", "o": {}})
    factory.return_value.close.assert_called_once()


def test_binance_api_key_only():
    import requests

    with Exchange("binance", api_key="dummy") as exchange:
        response = requests.Response()
        response.status_code = 200
        response._content = b'{"listenKey":"dummy"}'
        exchange._https.session.request = Mock(return_value=response)
        assert exchange._https.listen_key("POST") == {"listenKey": "dummy"}
        call = exchange._https.session.request.call_args
        assert call.kwargs["headers"] == {"X-MBX-APIKEY": "dummy"}
        assert call.kwargs["timeout"] == (5, 30)


@pytest.mark.parametrize("name", ["bitget", "binance"])
def test_margin_mode_contract(name):
    with Exchange(name) as exchange:
        exchange._https.post = Mock(return_value={"marginMode": "isolated"})
        trade = exchange.future.trade
        assert trade.set_margin_mode("BTC-USDT", "isolated") == "isolated"
        assert exchange._https.post.call_args.args[1]["symbol"] == "BTCUSDT"
        assert trade.set_hedge_mode(2) == 2
        with pytest.raises(ValueError):
            trade.set_margin_mode("BTC-USDT", "unknown")


def test_bitget_plan_page():
    with Exchange("bitget") as exchange:
        exchange._https.get = Mock(return_value={"entrustedList": [], "endId": "cursor"})
        result = exchange.future.trade.get_plan_orders("BTC-USDT", history=True, cursor="previous")
        assert result["endId"] == "cursor"
        assert exchange._https.get.call_args.args[1]["idLessThan"] == "previous"


def test_cancel_all_algo_contract():
    with Exchange("binance") as exchange:
        exchange._https.delete = Mock(return_value={"code": 200})
        assert exchange.future.trade.cancel_all_algo_orders("BTC-USDT")["code"] == 200
        exchange._https.delete.assert_called_once_with(
            "/fapi/v1/algoOpenOrders", {"symbol": "BTCUSDT"}, sign=True
        )
