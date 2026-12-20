from unittest.mock import Mock

import pytest
import requests

from pyccx.exceptions import UnsupportedOperationError
from pyccx.exchange.bitget.future.exception import BitgetFutureHttpsException
from pyccx.interface.exchange import Exchange


def test_market_symbols_and_unsupported():
    with Exchange("bitget") as exchange:
        market = exchange.future.market
        exchange._https.get = Mock(
            side_effect=[
                {"serverTime": "100"},
                [
                    {
                        "baseCoin": "BTC",
                        "quoteCoin": "USDT",
                        "pricePrecision": "2",
                        "quantityPrecision": "3",
                        "launchTime": "1000",
                    }
                ],
                [],
            ]
        )
        assert market.get_server_time() == 100
        assert market.get_symbol_info("BTC-USDT").volume_precision == 3
        assert market.get_recent_candles("BTC-USDT", 60) == []
        with pytest.raises(UnsupportedOperationError):
            market.get_historical_candles("BTC-USDT", 61, 0, 100)
        with pytest.raises(UnsupportedOperationError):
            market.subscribe_candles("BTC-USDT", 61, Mock())


def test_bitget_envelope_and_headers():
    with Exchange("bitget", api_key="dummy", secret_key="dummy", passphrase="dummy") as exchange:
        client = exchange._https
        response = requests.Response()
        response.status_code = 200
        response._content = b'{"code":"00000","data":{"value":1}}'
        client.session.request = Mock(return_value=response)
        assert client.post("/x", {"value": 1}, sign=True) == {"value": 1}
        assert "ACCESS-SIGN" in client.session.request.call_args.kwargs["headers"]
        response._content = b'{"code":"40001","msg":"private"}'
        with pytest.raises(BitgetFutureHttpsException):
            client.get("/x")


def test_public_stream_contract(monkeypatch):
    import json

    worker = Mock()
    factory = Mock(return_value=worker)
    monkeypatch.setattr("pyccx.interface.wss.Websocket", factory)
    with Exchange("bitget") as exchange:
        callback = Mock()
        exchange.future.market.subscribe_candles("BTC-USDT", 60, callback)
        assert factory.call_args.kwargs["heartbeat"]
        arg = json.loads(worker.send.call_args.args[0])["args"][0]
        assert arg == {
            "instType": "usdt-futures",
            "topic": "kline",
            "symbol": "BTCUSDT",
            "interval": "1m",
        }
        exchange._wss._on_message(
            json.dumps(
                {
                    "arg": arg,
                    "data": [
                        {
                            "start": "60000",
                            "open": "1",
                            "high": "2",
                            "low": "0",
                            "close": "1",
                            "volume": "3",
                        }
                    ],
                }
            )
        )
        assert callback.call_args.args[0].timestamp == 60
