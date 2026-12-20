import math
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Callable, List

from rich.progress import Progress

from pyccx.constant.time_frame import TimeFrame
from pyccx.interface.https import HttpsClient
from pyccx.interface.wss import WssClient
from pyccx.model.candle import Candle
from pyccx.model.symbol_info import SymbolInfo


class Market(ABC):
    def __init__(self, https: HttpsClient, wss: WssClient):
        self._https: HttpsClient = https
        self._wss: WssClient = wss

    @property
    @abstractmethod
    def max_candles(self) -> int:
        raise NotImplementedError()

    @abstractmethod
    def get_server_time(self) -> int:
        raise NotImplementedError()

    @abstractmethod
    def get_ping(self) -> int:
        raise NotImplementedError()

    @abstractmethod
    def get_symbols_info(self) -> List[SymbolInfo]:
        raise NotImplementedError()

    @abstractmethod
    def get_symbol_info(self, symbol: str) -> SymbolInfo:
        raise NotImplementedError()

    @abstractmethod
    def get_recent_candles(self, symbol: str, time_frame: TimeFrame) -> List[Candle]:
        raise NotImplementedError()

    @abstractmethod
    def get_historical_candles(
        self, symbol: str, time_frame: TimeFrame, start_timestamp: int, stop_timestamp
    ) -> List[Candle]:
        raise NotImplementedError()

    def get_candles(
        self,
        symbol: str,
        time_frame: TimeFrame,
        start_timestamp: int,
        stop_timestamp: int = None,
        progress: Progress = None,
    ):
        if time_frame <= 0:
            raise ValueError("Time frame must be positive")
        if stop_timestamp is None:
            stop_timestamp = datetime.now().timestamp() // time_frame * time_frame + time_frame
        span = self.max_candles * time_frame
        count = max(0, math.ceil((stop_timestamp - start_timestamp) / span))
        if progress is not None:
            task = progress.add_task(
                description=f"Downloading {symbol} {time_frame} Candles", total=count
            )
        candles = {}
        for index in range(count):
            start = start_timestamp + index * span
            stop = min(start + span, stop_timestamp)
            for candle in self.get_historical_candles(symbol, time_frame, start, stop):
                if start <= candle.timestamp < stop:
                    candles[candle.timestamp] = candle
            if progress is not None:
                progress.update(task, advance=1)
        return [candles[timestamp] for timestamp in sorted(candles)]

    @abstractmethod
    def subscribe_candles(
        self, symbol: str, time_frame: TimeFrame, on_message: Callable[[Candle], Any]
    ):
        raise NotImplementedError()

    def join_wss(self):
        self._wss.join()
