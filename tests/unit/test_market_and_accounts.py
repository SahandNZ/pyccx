from decimal import Decimal
from unittest.mock import Mock

import pytest

from pyccx.exceptions import UnsupportedOperationError
from pyccx.interface.exchange import Exchange
from pyccx.model.position import Position


def test_binance_market_contracts():
    with Exchange("binance") as exchange:
        market = exchange.future.market
        row = [60000, "1", "2", "1", "2", "3", 0, "0", 4]
        exchange._https.get = Mock(
            side_effect=[
                {"serverTime": 123},
                {
                    "symbols": [
                        {
                            "contractType": "PERPETUAL",
                            "symbol": "BTCUSDT",
                            "baseAsset": "BTC",
                            "quoteAsset": "USDT",
                            "onboardDate": 1000,
                            "pricePrecision": 2,
                            "quantityPrecision": 3,
                        }
                    ]
                },
                [row],
                [row],
            ]
        )
        assert market.get_server_time() == 123
        assert market.get_symbol_info("BTC-USDT").price_precision == 2
        assert market.get_recent_candles("BTC-USDT", 60)[0].trade == 4
        assert market.get_candles("BTC-USDT", 60, 60, 120)[0].timestamp == 60
        assert exchange._https.get.call_args.kwargs["params"]["endTime"] == 119999
        assert market.get_candles("BTC-USDT", 60, 120, 60) == []


def test_bitget_account_and_cancel_all():
    with Exchange("bitget") as exchange:
        trade = exchange.future.trade
        exchange._https.get = Mock(
            side_effect=[
                {"marginMode": "crossed", "crossedMarginLeverage": "3"},
                {"marginMode": "isolated", "isolatedLongLever": "2", "isolatedShortLever": "3"},
            ]
        )
        assert trade.get_leverage("BTC-USDT") == 3
        with pytest.raises(UnsupportedOperationError):
            trade.get_leverage("BTC-USDT")
        exchange._https.post = Mock(side_effect=[{"failureList": []}, {"failureList": [{}]}, {}])
        assert trade.cancel_all_orders()
        assert not trade.cancel_all_orders()
        with pytest.raises(UnsupportedOperationError):
            trade.cancel_all_orders("BTC-USDT")
        assert trade.set_hedge_mode(1) == 1


def test_binance_position_precision():
    position = Position.from_binance(
        {
            "symbol": "BTCUSDT",
            "positionAmt": "-0.000000000123",
            "marginType": "cross",
            "entryPrice": "123.00000001",
            "unRealizedProfit": "-0.01",
            "leverage": "5",
            "liquidationPrice": "0",
        }
    )
    assert position.volume == Decimal("0.000000000123")
    assert position.side == -1
    assert position.profit == Decimal("-0.01")


def test_bitget_positions():
    row = {
        "symbol": "BTCUSDT",
        "holdSide": "short",
        "marginMode": "crossed",
        "total": "0.012",
        "marginSize": "0.1",
        "openPriceAvg": "123.000001",
        "unrealizedPL": "-0.01",
        "liquidationPrice": "0",
        "leverage": "3",
    }
    with Exchange("bitget") as exchange:
        exchange._https.get = Mock(side_effect=[[row], [row, {**row, "holdSide": "long"}], []])
        trade = exchange.future.trade
        position = trade.get_open_position("BTC-USDT")
        assert position.volume == Decimal("0.012")
        assert position.side == -1
        with pytest.raises(UnsupportedOperationError):
            trade.get_open_position("BTC-USDT")
        assert trade.get_open_positions() == []
