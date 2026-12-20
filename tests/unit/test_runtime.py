from threading import Event
from unittest.mock import Mock

import pytest

from pyccx.app.job_queue import JobQueue
from pyccx.exchange.binance.future.wss import BinanceFutureWssClient
from pyccx.utils.ws import Websocket


def test_scheduler_registration_and_cancellation():
    context = Mock()
    queue = JobQueue(context)
    callback = Mock()
    callback.__name__ = "job"
    job = queue.run_repeating(callback, 60, when="open")
    assert job.aps_job.trigger.interval.total_seconds() == 60
    job.run(context, [], {})
    callback.assert_called_once_with(context)
    job.schedule_removal()
    assert job.removed
    queue.stop()
    queue.stop()
    with pytest.raises(ValueError):
        queue.run_repeating(callback, 60, when="invalid")


def test_subscription_dispatch_and_duplicate():
    client = BinanceFutureWssClient()
    client._send = Mock()
    first, second = Mock(), Mock()
    client.subscribe_stream("stream", first)
    client.subscribe_stream("stream", second)
    assert client._send.call_count == 1
    client._on_message('{"stream":"stream","data":{"value":1}}')
    first.assert_not_called()
    second.assert_called_once_with({"value": 1})
    client.close()


def test_reconnect_and_close(monkeypatch):
    connected = Event()
    first, second = Mock(), Mock()
    first.connect.side_effect = OSError
    second.connect.side_effect = lambda *args, **kwargs: connected.set()
    second.recv.side_effect = lambda: ""
    monkeypatch.setattr("websocket.WebSocket", Mock(side_effect=[first, second]))
    monkeypatch.setattr("random.random", lambda: 0)
    worker = Websocket("wss://example.invalid", Mock())
    try:
        assert connected.wait(3)
    finally:
        worker.close()
    assert not worker._thread.is_alive()


def test_concurrent_subscriptions_and_terminal_close(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    worker = Mock()
    factory = Mock(return_value=worker)
    monkeypatch.setattr("pyccx.interface.wss.Websocket", factory)
    client = BinanceFutureWssClient()
    barrier = Barrier(8)

    def subscribe():
        barrier.wait()
        client.subscribe_stream("same", Mock())

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda _: subscribe(), range(8)))
    factory.assert_called_once()
    worker.send.assert_called_once()
    client.close()
    client.close()
    worker.close.assert_called_once()
    with pytest.raises(RuntimeError):
        client.subscribe_stream("new", Mock())


def test_binance_market_routed_endpoint(monkeypatch):
    factory = Mock(return_value=Mock())
    monkeypatch.setattr("pyccx.interface.wss.Websocket", factory)
    client = BinanceFutureWssClient()
    client.subscribe_stream("btcusdt@kline_1m", Mock())
    assert factory.call_args.kwargs["url"] == "wss://fstream.binance.com/market/stream"
    client.close()


def test_scheduler_real_worker_shutdown():
    from threading import Event, Thread

    done = Event()
    failures = []
    queue = JobQueue(Mock())

    def callback(context):
        done.set()

    def start():
        try:
            queue.start()
        except Exception as exc:
            failures.append(exc)

    queue.run_once(callback)
    thread = Thread(target=start)
    thread.start()
    try:
        assert done.wait(5)
    finally:
        queue.stop()
        thread.join(5)
    assert not thread.is_alive()
    assert not failures
