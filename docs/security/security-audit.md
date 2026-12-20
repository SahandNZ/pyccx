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
