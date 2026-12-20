"""Run one offline scheduled callback and release resources."""

from threading import Event, Thread

from pyccx.app.application import Application
from pyccx.interface.exchange import Exchange


def main():
    finished = Event()

    def callback(context):
        print("Scheduled exchange:", context.exchange.exchange)
        finished.set()

    with Exchange("binance") as exchange:
        # Empty market selection avoids all network requests.
        app = Application(exchange, [], [])
        app.job_queue.run_once(callback)
        worker = Thread(target=app.start)
        worker.start()
        try:
            if not finished.wait(5):
                raise RuntimeError("Scheduled callback did not complete")
        finally:
            app.stop()
            worker.join()


if __name__ == "__main__":
    main()
