# Final acceptance matrix

| Criterion | Status | Evidence |
|---|---|---|
| Tests | Passed | 49 passed on both Python 3.11.6 and 3.12.6 |
| Line coverage | Passed | 83.63% |
| Branch coverage | Passed | 60.59% measured |
| Exchange API correctness | Failed | Documented original futures contracts largely implemented and mocked; private streaming and advanced account variants remain unsupported, live behavior unverified |
| Financial precision | Passed | Decimal balance, order and position tests |
| Authentication and HTTP | Passed | Mocked signing, errors, timeout, retry tests |
| WebSocket lifecycle | Passed | Mocked shutdown, reconnect, subscription tests |
| Scheduling | Passed | Registration, cancellation and application lifecycle mocks |
| Concurrency | Passed | Eight concurrent duplicate subscription requests create one worker; repeated close tested; broader stress coverage pending |
| Dependency audit | Passed | pip-audit 2.10.1, no known vulnerabilities in development environment |
| Ruff checks | Passed | lint and format |
| Wheel and sdist build | Passed | Hatchling built both artifacts |
| Clean installation | Passed | Wheel and sdist installed outside checkout, mocked account and market smoke tests passed |
| Python compatibility | Passed | Python 3.11.6 and 3.12.6 |
| CI configuration | Passed | Python 3.11/3.12 matrix and coverage |
| Remote CI | Blocked | No remote execution authorized |
| Documentation and portfolio | Passed | Updated repository files |
| Local commits | Passed | Conventional commits |
| Historical credential remediation | Blocked | Owner rotation required |
| License and ownership | Blocked | Owner decision required |

Technical acceptance and release candidate readiness remain incomplete. Publication and live trading readiness are blocked.

## Remaining coverage gaps

- pyccx/app/job_queue.py: 11 uncovered lines out of 51.
- pyccx/data/__init__.py: 22 uncovered lines out of 39.
- pyccx/data/live.py: 42 uncovered lines out of 81.
- pyccx/data/local.py: 21 uncovered lines out of 71.
- pyccx/exchange/binance/future/encoder.py: 9 uncovered lines out of 22.
- pyccx/exchange/bitget/future/decoder.py: 23 uncovered lines out of 23.
- pyccx/exchange/bitget/future/decorator.py: 19 uncovered lines out of 19.
- pyccx/exchange/bitget/future/encoder.py: 24 uncovered lines out of 24.
- pyccx/exchange/bitget/future/ws.py: 2 uncovered lines out of 2.
- pyccx/exchange/bitget/future/wss.py: 2 uncovered lines out of 9.
- pyccx/interface/market.py: 13 uncovered lines out of 60.
- pyccx/interface/trade.py: 11 uncovered lines out of 45.
- pyccx/interface/user.py: 2 uncovered lines out of 2.
- pyccx/model/position.py: 16 uncovered lines out of 46.
- pyccx/model/symbol_info.py: 8 uncovered lines out of 31.
