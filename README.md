# PyCCX

Python SDK for cryptocurrency futures exchange integration, with synchronous REST
clients, threaded WebSocket market data, domain models and optional application scheduling.

## Installation

Python 3.11 and 3.12 are locally tested. Install from a checkout:

```sh
python -m pip install .
```

## Public market data

```python
from pyccx.interface.exchange import Exchange
from pyccx.constant.time_frame import TimeFrame

with Exchange("binance") as exchange:
    candles = exchange.future.market.get_recent_candles("BTC-USDT", TimeFrame.MIN15)
    print(len(candles))
```

Use `Exchange("bitget")` for public Bitget V3 market data. Public requests need no credentials.

## Capabilities

See the [capability and migration matrix](docs/architecture/exchange-capabilities.md).
Binance USDT futures and Bitget USDT futures are partially implemented. Live
compatibility has not been established. Spot, wallet, some advanced private operations raise unsupported-operation errors.

## Architecture

```mermaid
flowchart TD
    Application --> Context
    Application --> JobQueue
    Context --> LiveData
    LiveData --> LocalData
    Exchange --> Future
    Future --> Market
    Future --> Trade
    Market --> HTTP
    Trade --> HTTP
    Market --> WebSocket
    HTTP --> Signing
    Market --> Models
    Trade --> Models
```

The exchange factory creates exchange-specific market and trade adapters
sharing HTTP and WebSocket clients. See [architecture](docs/architecture/overview.md).

## Streaming

```python
from pyccx.interface.exchange import Exchange

with Exchange("binance") as exchange:
    exchange.future.market.subscribe_candles("BTC-USDT", 60, print)
    exchange.future.market.join_wss()
```

Callbacks run on the connection worker. Closing the exchange interrupts reconnect
backoff and joins workers. A callback must return promptly for shutdown to finish.

## Authentication and errors

Supply `api_key`, `secret_key` and for Bitget `passphrase` explicitly, preferably
from environment variables. Public GET requests omit authentication headers.
HTTP defaults to a five-second connect timeout and 30-second read timeout. Configure both with Exchange(timeout=(connect, read)).
Only unsigned GET requests have bounded retries. Rate limits raise
`RateLimitError`. Other SDK exceptions live in `pyccx.exceptions`.
A timed-out financial operation can have executed on the exchange.
Reconcile through order identifiers before submitting another request.

Balances, order prices/quantities and position amounts use Decimal; candles retain floating-point OHLCV values for
DataFrame compatibility. Candle timestamps are Unix seconds and datetimes UTC.

## Development

```sh
python -m pip install -e '.[dev]'
ruff check pyccx tests examples
ruff format --check pyccx tests examples
pytest --cov=pyccx
python -m build
```

Default tests use mocked transports and synthetic values. The CI workflow runs
local-equivalent checks. Examples cover public data, mocked trading, CSV and offline scheduling. See the [getting started guide](docs/guides/getting-started.md).

## Security and licensing

See [security audit](docs/security/security-audit.md) and
[modernization status](docs/development/modernization-progress.md).
The package metadata includes an MIT classifier, but the repository has no
verified license file. Distribution rights remain unresolved.

Private event subscriptions are available through Exchange.subscribe_private(channel, callback). They require explicit credentials and expose raw exchange event payloads. The local contract tests use synthetic credentials; live event behavior remains unverified. Binance supports orders, account and positions (account-update events); Bitget Classic supports orders and positions.
