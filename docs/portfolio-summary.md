# PyCCX portfolio summary

Python futures-exchange SDK with shared synchronous HTTP transport, threaded
WebSocket subscriptions, exchange-specific signing and market-data models.

Original development began July 21, 2023 according to Git history, with
contributions recorded from Sahand Nazarzadeh and Hamid Moradi. Modernization
adds explicit timeouts, secure TLS, bounded retries, deterministic mocked
contracts, partial Bitget migration and Binance Algo stop-market operations.

## Technology and architecture

Python, Requests, websocket-client, Pandas, NumPy, APScheduler, Rich, Hatchling,
pytest, Ruff and GitHub Actions. Adapter and factory patterns are used through
Exchange, Future, Market and Trade, with shared transport composition.

## Verified results

58 tests passed with 84.06% line and 61.40% branch coverage on Python 3.11.6 and 3.12.6 during local
validation. Ruff lint and formatting checks passed. Wheel and sdist built
successfully and wheel import smoke tests were performed in an isolated environment.
GitHub CI passed on Python 3.11 and 3.12 for commit f805b5f ([SDK checks run 50668222270](https://github.com/SahandNZ/pyccx/actions/runs/50668222270)). No live financial operations
were performed.

## Limitations

Partial exchange coverage, incomplete private Bitget migration, no private
WebSocket streams, partial Algo support and incomplete edge-case testing.
The owner confirmed ownership and approved the MIT license. Existing contributor attribution is preserved.

Suggested GitHub description: Python SDK for futures exchange integration,
market data, signed REST requests and threaded WebSocket subscriptions.

Topics: python, sdk, cryptocurrency, futures, rest-api, websocket,
api-integration, pytest, backend-engineering.

Case study: historical architecture; security and lifecycle defects; adapter
contract migration; mocked regression testing; packaging and remaining gaps.
