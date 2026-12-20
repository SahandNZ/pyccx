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
