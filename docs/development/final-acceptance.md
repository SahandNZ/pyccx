# Final acceptance matrix

| Criterion | Status | Evidence |
|---|---|---|
| Tests | Passed | 58 passed on both Python 3.11.6 and 3.12.6 |
| Line coverage | Passed | 84.06% |
| Branch coverage | Passed | 61.40% measured |
| Exchange API correctness | Blocked | Documented REST and public/private streaming contracts implemented and mocked; external live validation prohibited by project scope |
| Financial precision | Passed | Decimal balance, order and position tests |
| Authentication and HTTP | Passed | Mocked signing, errors, timeout, retry tests |
| WebSocket lifecycle | Passed | Mocked shutdown, reconnect, subscription tests |
| Scheduling | Passed | Registration, cancellation and actual offline one-shot worker shutdown |
| Concurrency | Passed | Eight concurrent duplicate subscription requests create one worker; repeated close tested; broader stress coverage pending |
| Dependency audit | Passed | pip-audit 2.10.1, no known vulnerabilities in development environment |
| Ruff checks | Passed | lint and format |
| Wheel and sdist build | Passed | Hatchling built both artifacts |
| Clean installation | Passed | Wheel and sdist installed outside checkout, mocked account and market smoke tests passed |
| Python compatibility | Passed | Python 3.11.6 and 3.12.6 |
| CI configuration | Passed | Python 3.11/3.12 matrix and coverage |
| Remote CI | Passed | [SDK checks run 50668222270](https://github.com/SahandNZ/pyccx/actions/runs/50668222270) on commit f805b5f, Python 3.11 and 3.12 |
| Documentation and portfolio | Passed | Updated repository files |
| Local commits | Passed | Conventional commits |
| Historical credential remediation | Owner acknowledged | Owner indicated the issue is OK; rotation was not independently verified |
| License and ownership | Passed | Owner confirmed ownership and MIT authorization; LICENSE added |

Local and GitHub release-candidate checks passed. Live trading behavior remains unverified.

## Remaining coverage gaps

- pyccx/data/__init__.py: 22 uncovered lines out of 39.
- pyccx/exchange/binance/future/encoder.py: 9 uncovered lines out of 22.
- pyccx/exchange/bitget/future/decoder.py: 23 uncovered lines out of 23.
- pyccx/exchange/bitget/future/decorator.py: 19 uncovered lines out of 19.
- pyccx/exchange/bitget/future/encoder.py: 24 uncovered lines out of 24.
- pyccx/exchange/bitget/future/ws.py: 2 uncovered lines out of 2.
- pyccx/interface/market.py: 13 uncovered lines out of 60.
- pyccx/interface/trade.py: 11 uncovered lines out of 45.
- pyccx/interface/user.py: 2 uncovered lines out of 2.
- pyccx/model/position.py: 16 uncovered lines out of 46.
- pyccx/model/symbol_info.py: 8 uncovered lines out of 31.
- pyccx/utils/ws.py: 23 uncovered lines out of 90.

Private WebSocket event transport is mock tested; live account events, exchange-specific account variants and continuous long-running stream behavior require authorized external validation. Full UTA private trading, spot, wallet and unimplemented strategy variants remain outside the advertised SDK contract.
