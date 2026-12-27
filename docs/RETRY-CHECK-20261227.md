# Retry check 2026-12-27

Residual retry surface; resilience/provider/adapter/a2b covered by
retry-sweep 2026-12-26, not redone. Probe first.

## Defects (new sole authority `src/common/retry_value.py`)
1. `Task.max_retries/retry_count/attempt_count/timeout_seconds` garbage
   (`"false"`/True/NaN/containers/`10**9`/negative) stored untouched and
   compared in the retry loop / shown to frontend. Now judged in
   `Task.__post_init__`: max_retries true int clamped [0,10] (explicit 0
   kept), counters [0,10000], timeout [1,86400], garbage reads defaults.
2. Pinned-spec snapshot rebuild `int(spec or 3)` crashed on container /
   string / NaN, read True as 1, `10**9` unbounded. Now delegated.
3. Gateway task read `int(t.max_retries or 0)` crashed the whole list on
   a container row. Now `count_or_zero`.
4. `EvaluationCriteria.max_retries` container stored untouched. Judged.

## Verification
Guards red 4 -> green 4 (`--noconftest`, high load; CI terminal decides).
Retry-sweep regression 7 passed, 2 failed pre-existing env (missing
tenacity in local venv); dispatch-retry collection error pre-existing
(missing error_types, sparse tree). Stock bad rows read-cleaned, not
rewritten (deletion awaits Hughes). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine.
