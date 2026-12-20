from decimal import Decimal
from unittest.mock import Mock

import pytest

from pyccx.exceptions import UnsupportedOperationError
from pyccx.interface.exchange import Exchange
from pyccx.model.balance import Balance
from pyccx.model.candle import Candle


def test_balance_precision():
    balance = Balance.from_binance(
        {"asset": "USDT", "balance": "12345678.00000001", "availableBalance": "0.00000001"}
    )
    assert balance.total == Decimal("12345678.00000001")
    assert balance.available == Decimal("0.00000001")


def test_bitget_balance_and_leverage():
    with Exchange("bitget") as exchange:
        exchange._https.get = Mock(
            return_value=[
                {
                    "marginCoin": "USDT",
                    "available": "1.001",
                    "locked": "0",
                    "accountEquity": "1.001",
                }
            ]
        )
        exchange._https.post = Mock()
        trade = exchange.future.trade
        assert trade.get_balance().total == Decimal("1.001")
        assert trade.set_leverage("BTC-USDT", 3)
        assert exchange._https.post.call_args.args[1]["symbol"] == "BTCUSDT"
        with pytest.raises(UnsupportedOperationError):
            trade.set_market_order("BTC-USDT", 1, 1)


def test_bitget_candles():
    with Exchange("bitget") as exchange:
        exchange._https.get = Mock(return_value=[["60000", "1", "2", "1", "2", "3", "4"]])
        candles = exchange.future.market.get_historical_candles("BTC-USDT", 60, 60, 120)
        assert candles[0].timestamp == 60
        assert candles[0].datetime.utcoffset().total_seconds() == 0
        assert Candle.from_list(candles[0].to_list()).trade is None


def test_binance_algo():
    with Exchange("binance") as exchange:
        exchange._https.post = Mock(return_value={"algoId": 42})
        exchange._https.get = Mock(return_value={"algoId": 42})
        exchange._https.delete = Mock(return_value={"code": 200})
        trade = exchange.future.trade
        assert trade.set_stop_market_order("BTC-USDT", -1, Decimal("0.00001"), 123) == "42"
        assert exchange._https.post.call_args.args[1]["triggerPrice"] == "123"
        assert exchange._https.post.call_args.args[1]["side"] == "SELL"
        assert trade.get_algo_order(42)["algoId"] == 42
        assert trade.cancel_algo_order(42)["code"] == 200
        with pytest.raises(ValueError):
            trade.set_stop_market_order("BTC-USDT", -1, -1, 123)
