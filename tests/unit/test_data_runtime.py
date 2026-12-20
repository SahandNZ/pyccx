from unittest.mock import Mock

from pyccx.app.application import Application
from pyccx.data.local import LocalData
from pyccx.interface.exchange import Exchange
from pyccx.model.candle import Candle
from pyccx.utils.pandas import resample_time_frame


def candle(timestamp):
    return Candle.from_list([timestamp, 1, 2, 0, 1, 3, 4])


def test_csv_and_resample(tmp_path, monkeypatch):
    monkeypatch.setattr("pyccx.data.local.CANDLE_DIR", str(tmp_path))
    with Exchange("binance") as exchange:
        local = LocalData(exchange)
        local.market.get_candles = Mock(return_value=[candle(60)])
        rows = local._check_candles("BTC-USDT", 60, [candle(120), candle(0), candle(0)])
        assert [row.timestamp for row in rows] == [0, 60, 120]
        local._save_candles("BTC-USDT", 60, rows)
        assert local._load_candles("BTC-USDT", 60)[1].timestamp == 60
        df = local.load_dataframe("BTC-USDT", 60)
        result = resample_time_frame(df, 60, 120)
        assert result.iloc[0].volume == 6


def test_application_lifecycle():
    app = Application.from_dict(
        {"exchange": "binance", "symbols": ["BTC-USDT"], "time_frames": [60]}
    )
    app.context.refresh = Mock()
    app.job_queue.start = Mock()
    app.job_queue.stop = Mock()
    app.context.exchange.close = Mock()
    assert app.context.pairs == [("BTC-USDT", 60)]
    app.start()
    app.context.refresh.assert_called_once()
    app.job_queue.start.assert_called_once()
    app.stop()
    app.job_queue.stop.assert_called_once()
    app.context.exchange.close.assert_called_once()


def test_candle_websocket_and_dataframe():
    item = Candle.from_binance_ws(
        {"t": 60000, "o": "1", "h": "2", "l": "0", "c": "1", "v": "3", "n": 4}
    )
    assert item.timestamp == 60
    assert Candle.to_dataframe([item]).iloc[0].trade == 4


def test_timeframe_conversion():
    from pyccx.constant.time_frame import TimeFrame

    for value in (60, 300, 3600, 86400, 604800, 2592000):
        assert TimeFrame.from_str(TimeFrame.to_str(value)) == value


def test_live_refresh_empty_and_repeated(tmp_path, monkeypatch):
    from pyccx.data.live import LiveData

    monkeypatch.setattr("pyccx.data.local.CANDLE_DIR", str(tmp_path))
    with Exchange("binance") as exchange:
        data = LiveData(exchange, ["BTC-USDT"], [60], candles_count=1)
        exchange.future.market.get_candles = Mock(return_value=[])
        data.refresh()
        assert data.get_candles("BTC-USDT", 60) == []
        data.refresh()
        assert data.get_dataframe("BTC-USDT", 60).empty
