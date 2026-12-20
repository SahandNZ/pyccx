from decimal import Decimal
from unittest.mock import Mock

import pytest

from pyccx.exceptions import UnsupportedOperationError
from pyccx.exchange.binance.future.decoder import order_status_decoder
from pyccx.interface.exchange import Exchange


def test_binance_private_contracts():
    order = {
        "orderId": 1,
        "symbol": "BTCUSDT",
        "time": 1000,
        "type": "LIMIT",
        "status": "NEW",
        "side": "BUY",
        "origQty": "0.00001",
        "price": "10.000001",
    }
    position = {
        "symbol": "BTCUSDT",
        "positionAmt": "1",
        "marginType": "cross",
        "entryPrice": "10",
        "unRealizedProfit": "-1",
        "leverage": "3",
        "liquidationPrice": "0",
    }
    with Exchange("binance") as exchange:
        trade = exchange.future.trade
        exchange._https.get = Mock(
            side_effect=[
                [{"asset": "USDT", "balance": "1.001", "availableBalance": "1"}],
                [position],
                order,
                [order],
                [position],
            ]
        )
        exchange._https.post = Mock(side_effect=[{"leverage": 3}, {"orderId": 1}, {"orderId": 2}])
        exchange._https.delete = Mock()
        assert trade.get_balance().total == Decimal("1.001")
        assert int(trade.get_leverage("BTC-USDT")) == 3
        assert trade.get_order("BTC-USDT", "1").price == Decimal("10.000001")
        assert trade.get_open_orders("BTC-USDT")[0].symbol == "BTC-USDT"
        assert trade.get_open_position("BTC-USDT").volume == Decimal("1")
        assert trade.set_leverage("BTC-USDT", 3) == 3
        assert trade.set_market_order("BTC-USDT", 1, 1) == 1
        assert trade.set_limit_order("BTC-USDT", -1, 1, 10) == 2
        assert trade.cancel_order("BTC-USDT", "1")
        assert trade.cancel_all_orders("BTC-USDT")
        with pytest.raises(UnsupportedOperationError):
            _ = exchange.spot
        with pytest.raises(UnsupportedOperationError):
            _ = exchange.wallet


@pytest.mark.parametrize("status", ["NEW", "PARTIALLY_FILLED", "FILLED", "CANCELED", "EXPIRED"])
def test_status_mapping(status):
    assert order_status_decoder(status) in (1, 2, 3, 4)


def test_unknown_status():
    with pytest.raises(ValueError):
        order_status_decoder("UNKNOWN")


@pytest.mark.parametrize("volume", [0, -1, "NaN", "Infinity", "bad"])
def test_invalid_order_amount(volume):
    with Exchange("binance") as exchange:
        exchange._https.post = Mock()
        with pytest.raises(ValueError):
            exchange.future.trade.set_market_order("BTC-USDT", 1, volume)
        exchange._https.post.assert_not_called()
