"""Round-trip synthetic candles through local CSV storage."""

from pathlib import Path
from tempfile import TemporaryDirectory

from pyccx.model.candle import Candle


def main():
    with TemporaryDirectory() as directory:
        path = Path(directory) / "candles.csv"
        candles = [Candle.from_list([60, 1, 2, 0, 1, 3, 4])]
        Candle.to_csv(candles, path, "w")
        print(Candle.to_dataframe(Candle.from_csv(path)))


if __name__ == "__main__":
    main()
