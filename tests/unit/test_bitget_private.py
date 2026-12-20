from decimal import Decimal
from unittest.mock import Mock

import pytest

from pyccx.interface.exchange import Exchange


def test_classic_orders():
    row = {
        "symbol": "BTCUSDT",
        "size": "0.00000001",
        "orderId": "42",
        "price": "123.00000001",
        "state": "live",
        "side": "buy",
        "orderType": "limit",
        "cTime": "1000",
    }
    with Exchange("bitget") as exchange:
        trade = exchange.future.trade
        exchange._https.post = Mock(return_value={"orderId": "42"})
        exchange._https.get = Mock(side_effect=[row, {"entrustedList": [row]}])
        with pytest.raises(ValueError):
            trade.set_market_order("BTC-USDT", 1, 1)
        assert (
            trade.set_limit_order("BTC-USDT", 1, Decimal("0.00000001"), 123, margin_mode="crossed")
            == "42"
        )
        assert exchange._https.post.call_args.args[1]["size"] == "0.00000001"
        assert trade.get_order("BTC-USDT", "42").price == Decimal("123.00000001")
        assert trade.get_open_orders()[0].status == 1
        assert trade.cancel_order("BTC-USDT", "42")


def test_trigger_order_contract():
    with Exchange("bitget") as exchange:
        trade = exchange.future.trade
        exchange._https.post = Mock(
            side_effect=[{"orderId": "42"}, {"successList": [{"orderId": "42"}], "failureList": []}]
        )
        assert (
            trade.set_stop_market_order(
                "BTC-USDT", -1, "0.001", "123.0001", margin_mode="isolated", reduce_only=True
            )
            == "42"
        )
        params = exchange._https.post.call_args.args[1]
        assert params["planType"] == "normal_plan"
        assert params["triggerPrice"] == "123.0001"
        assert params["reduceOnly"] == "yes"
        assert trade.cancel_plan_order("BTC-USDT", "42")
