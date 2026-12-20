# Security audit

Historical blob scan (heuristic credential assignments). Potential matches, values omitted:

- 739d448cd7dd scripts/config.json
- a17d836fe775 example/config.json

Rotate any genuine credentials; historical exposure persists. Scanner does not detect every secret type.

## Resolved
TLS certificate and hostname verification, unsigned public headers, bounded
public retries, HTTP timeout and session cleanup.

## Remaining
Historical credential candidates above require owner review and rotation if
genuine. Dependency audit and broader secret scanning are separate checks.
Private order timeouts need reconciliation. Coverage of private operations
and network edge cases remains incomplete.

## Historical exposure assessment

The two blobs remain reachable from the local origin/master tracking ref
(remote visibility has not been independently checked).

| Historical path | Introduction candidate | Finding |
|---|---|---|
| scripts/config.json | 4180085 (2023-09-03) | Two 64-character credential-shaped values |
| example/config.json | fffafa2 (2023-07-21) | Multiple nonempty credential-shaped values of lengths 18–64 |

Neither path is present in the current tree. Values are potentially real,
were not validated externally, and require owner review and rotation/revocation.
Historical access may permit account reads or trading depending on permissions.
Current example credentials are sanitized. No history rewriting or push occurred.

Initial pip-audit reported 12 advisory entries (including duplicates) in pip
24.2. The development installer was upgraded. See the subsequent audit result
in the progress tracker.

Final scan: pip-audit 2.10.1, 2026-12-20, Python 3.12.6 development environment (runtime and development dependencies plus pip). No known vulnerabilities found. Previous findings were in pip itself. Isolated build dependencies were not separately audited.

Owner remediation: revoke or rotate historical API keys, secrets and passphrases if genuine; inspect account activity and permissions; confirm licensing before publication.

Final tracked-text heuristic rescan found no matching credential-shaped assignments. pip-audit 2.10.1 repeated successfully in the development environment on 2026-12-20 and reported no known vulnerabilities. Historical exposure remains unresolved.

Private event authentication and renewal use synthetic credentials in tests. Bitget timestamp interpretation requires live confirmation. Final development-environment pip-audit scan again reported no known vulnerabilities.

On 2026-12-20 the owner acknowledged the historical credential remediation issue as OK and authorized repository publication. Actual rotation was not independently verified. Historical values remain in Git history and were never tested.
