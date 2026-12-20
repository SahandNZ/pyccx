"""Bitget public market data using the documented V3 endpoints."""

from time import time

from pyccx.exceptions import UnsupportedOperationError
from pyccx.interface.market import Market
from pyccx.model.candle import Candle
from pyccx.model.symbol_info import SymbolInfo

INTERVALS = {
    60: "1m",
    180: "3m",
    300: "5m",
    900: "15m",
    1800: "30m",
    3600: "1H",
    14400: "4H",
    21600: "6H",
    43200: "12H",
    86400: "1D",
}


class BitgetFutureMarket(Market):
    @property
    def max_candles(self):
        return 100

    def get_server_time(self):
        return int(self._https.get("/api/v3/market/time")["serverTime"])

    def get_ping(self):
        return round(self.get_server_time() - time() * 1000)

    def get_symbols_info(self):
        rows = self._https.get("/api/v3/market/instruments", {"category": "USDT-FUTURES"})
        result = []
        for row in rows:
            item = SymbolInfo()
            item.symbol = row["baseCoin"] + "-" + row["quoteCoin"]
            item.base_asset = row["baseCoin"]
            item.quote_asset = row["quoteCoin"]
            item.price_precision = int(row["pricePrecision"])
            item.volume_precision = int(row["quantityPrecision"])
            item.on_board_timestamp = int(row["launchTime"]) // 1000
            result.append(item)
        return result

    def get_symbol_info(self, symbol):
        return next(item for item in self.get_symbols_info() if item.symbol == symbol)

    def get_recent_candles(self, symbol, time_frame):
        stop = int(time()) // time_frame * time_frame + time_frame
        return self.get_historical_candles(
            symbol, time_frame, stop - self.max_candles * time_frame, stop
        )

    def get_historical_candles(self, symbol, time_frame, start_timestamp, stop_timestamp):
        if time_frame not in INTERVALS:
            raise UnsupportedOperationError("Bitget interval unavailable")
        limit = min(self.max_candles, (stop_timestamp - start_timestamp) // time_frame)
        if limit <= 0:
            return []
        rows = self._https.get(
            "/api/v3/market/history-candles",
            {
                "category": "USDT-FUTURES",
                "symbol": symbol.replace("-", ""),
                "interval": INTERVALS[time_frame],
                "startTime": str(int(start_timestamp * 1000)),
                "endTime": str(int(stop_timestamp * 1000)),
                "limit": str(int(limit)),
            },
        )
        return sorted(
            (
                Candle.from_bitget(row)
                for row in rows
                if start_timestamp <= int(row[0]) / 1000 < stop_timestamp
            ),
            key=lambda item: item.timestamp,
        )

    def subscribe_candles(self, symbol, time_frame, on_message):
        if time_frame not in INTERVALS:
            raise UnsupportedOperationError("Bitget interval unavailable")

        def convert(row):
            on_message(
                Candle.from_bitget(
                    [
                        row["start"],
                        row["open"],
                        row["high"],
                        row["low"],
                        row["close"],
                        row["volume"],
                    ]
                )
            )

        self._wss.subscribe_stream((symbol.replace("-", ""), INTERVALS[time_frame]), convert)
