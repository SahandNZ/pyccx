# Repository audit

Baseline 0a65f02 (2023 project, 0.1.33). Original contributors recorded in Git include Sahand Nazarzadeh and Hamid Moradi.

## Initial findings and remediation

| Severity | Finding | Current disposition |
|---|---|---|
| Critical | TLS verification disabled in WebSocket | Restored certificate and hostname verification |
| Critical | Historical credential-shaped values | Owner acknowledged remediation; see security audit |
| Critical | Examples submitted live orders and changed leverage | Replaced with offline examples |
| High | Missing HTTP timeouts, sessions and retry policy | Bounded unsigned GET retries, session lifecycle, timeout |
| High | Unbounded WebSocket workers, busy loops, missing shutdown | Bounded reconnect, cancellation, subscription locks |
| High | Broken Bitget imports and V1 API endpoints | Classic V2 private and V3 public contracts |
| High | Binance order query path and obsolete conditional order endpoint | Corrected and migrated to Algo API |
| High | Keyword-only encoding caused positional arguments to bypass conversion | Signature binding and regression tests |
| High | Monetary values rounded or converted through binary floats | Decimal balances, order and position amounts |
| Medium | Local candle recursion and empty updates | Bounded gap requests, empty response handling |
| Medium | No CI, incompatible declared Python floor | Local Python 3.11/3.12 validation and CI |
| Medium | Unverified MIT classifier | Owner confirmed MIT licensing; LICENSE added |
| Medium | No docs or tests | Capability matrix, offline contract suite, guides |

## Architecture inventory

- interface: Exchange factory, Future aggregate, Market and Trade contracts, HTTP and WebSocket clients. Spot, Wallet and User are placeholders.
- exchange: Binance and Bitget futures adapters, signing, encoding, response mapping. Legacy Bitget encoders/decoders remain as historical import compatibility code; current adapters use current contracts.
- model/constant: balances, OHLCV candles, orders, positions, symbol metadata and integer constants.
- app: Application, Context, Job and JobQueue with a blocking APScheduler.
- data: local CSV history and in-memory refresh; Pandas resampling.
- utils/defaults: filesystem, configuration, factory helpers, network worker.
- examples: offline trading fixture, public data/streaming and offline scheduling.

The flat package layout preserves existing imports. Further generic abstractions
or a src move add little benefit for the current size. The capability matrix
records exact supported boundaries. Advanced account types, private WebSocket
authentication and live validation remain outside the locally verified scope.

## Priorities

Security and transport, exchange contracts, data and application lifecycle,
tests and packaging, documentation and publication decisions. See the
modernization tracker and final acceptance matrix for measured status.
