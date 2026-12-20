"""Print public candle updates until interrupted."""

import argparse

from pyccx.interface.exchange import Exchange


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--exchange", choices=["binance", "bitget"], default="binance")
    parser.add_argument("--symbol", default="BTC-USDT")
    args = parser.parse_args()
    with Exchange(args.exchange) as exchange:
        market = exchange.future.market
        market.subscribe_candles(
            args.symbol, 60, lambda candle: print(candle.datetime, candle.close)
        )
        try:
            market.join_wss()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
