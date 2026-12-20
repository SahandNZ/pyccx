"""Public market and offline trading examples."""

from unittest.mock import Mock

from pyccx.constant.order_side import OrderSide
from pyccx.interface.exchange import Exchange


def future_market_examples(exchange, symbol, time_frame):
    market = exchange.future.market
    print("Server time:", market.get_server_time())
    print("Price precision:", market.get_symbol_info(symbol).price_precision)
    candles = market.get_recent_candles(symbol, time_frame)
    print("Candles:", len(candles))


def future_trade_examples(exchange, symbol):
    # A fresh isolated client with a mocked transport. No account calls.
    with Exchange(exchange.exchange) as offline:
        offline._https.post = Mock(return_value={"orderId": "example"})
        options = {"margin_mode": "crossed"} if offline.exchange == "bitget" else {}
        order_id = offline.future.trade.set_limit_order(
            symbol, OrderSide.BUY, "0.001", "20000", **options
        )
        print("Mock order:", order_id)


def future_examples(exchange, symbol, time_frame):
    future_market_examples(exchange, symbol, time_frame)
    future_trade_examples(exchange, symbol)
