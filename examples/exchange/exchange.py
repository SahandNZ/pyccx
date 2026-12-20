"""Run public market examples or offline order serialization."""

import argparse

from examples.exchange.future import future_examples, future_trade_examples
from pyccx.interface.exchange import Exchange


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--exchange", choices=["binance", "bitget"], default="binance")
    parser.add_argument("--symbol", default="BTC-USDT")
    parser.add_argument("--time-frame", type=int, default=60)
    parser.add_argument("--mock-only", action="store_true")
    args = parser.parse_args()
    with Exchange(args.exchange) as exchange:
        if args.mock_only:
            future_trade_examples(exchange, args.symbol)
        else:
            future_examples(exchange, args.symbol, args.time_frame)


if __name__ == "__main__":
    main()
