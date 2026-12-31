# QUOTA-CHECK-D 20261228

Residual quota shapes after quota-check-b/c and limit-check-d/e.
Judgement stays with the single authority
`src/common/limit_value.py` (new `judged_quota_limit` /
`MAX_QUOTA_LIMITS`); sensitive-key judgement delegates to
`auth_value`, split-secret/shadow to `grant_value`, secret
shape to `session_value`. No second copy.

## Defects (probe-proven, temp-only) and fixes

1. **Huge per-type limit = unlimited.** `create_quota` /
   direct `Quota` accepted limit `1e308` for every resource
   type; allocation/commit of `1e308` succeeded. Per-type
   ceilings now judge the limit (cpu 1e6, memory/storage
   2^63-1 bytes, token 1e12, time 3660 days, cost 1e9);
   a mutated huge stored limit reads exhausted
   (available 0, utilization 1), never unlimited.
2. **Env warning echoed raw value.** A malformed
   `JARVIS_DEFAULT_COST_QUOTA` was logged verbatim
   (secret-shaped and 100k-char values included). The
   warning now names the variable only.
3. **Usage snapshot secret echo.** `get_usage` snapshot
   allocations echoed mutated secret-shaped id and garbage
   timestamps verbatim. Snapshot id is judged (secret-shaped
   ids now refused by `judged_allocation_id`), quota_id is
   reconstructed from the matched key, timestamps are exact
   datetimes only; usage limit is ceiling-judged.
4. **Metadata split-secret / sensitive synonyms.**
   Separator-split secret values (`s.k-<token>`) and
   `csrf`/`jwt` keys rode quota metadata past exact-secret
   redaction. They are dropped recursively; `author` keeps.
5. **Quota timestamps unjudged.** A directly built `Quota`
   accepted secret-shaped string timestamps. Exact
   `datetime` only.

## Verification

Guard `tests/test_quota_check_d_20261228.py` red 5 -> green 5.
Narrow regression quota b/c/d + limit-e 21 passed, quota
sweep-b 5 passed after expanding sparse checkout to the
sidecar (initial reds were the sparse-tree missing-sidecar
baseline, `--noconftest` labelled, CI is terminal truth).
Ruff F,E9 clean. Premerge script not in sparse tree, not run
honestly. Tests zero deleted.

Stock bad rows are not rewritten or deleted (Hughes-approved
deletion needs backup + list + CI-green round; not done here).
Deployment note: limits above the per-type ceiling are now
refused; secret-shaped allocation ids are refused.
Unverified: CI terminal state, full conftest, resident old
tree, Windows real machine, real accounts.
