# Backoff check 2026-12-27

Residual backoff surface; resilience/provider config/adapter/a2b/
workflow/supervisor covered by retry sweep 2026-12-26 and retry-check,
not redone. Probe first.

## Defects (new sole authority `src/common/backoff_value.py`)
1. Scheduler stored backoff triple: tampered stock rows crashed
   `float(row)`/`attempt` arithmetic in `_fail`, a negative base
   jumped straight to the cap, and an unbounded finite cap
   (enqueue accepted `1e308`) overflowed the `retry_at` timedelta,
   leaving the job running. Now judged: base/cap bounded to 366 days,
   multiplier [1,1000], garbage reads defaults, enqueue clamps.
2. Provider `Retry-After` header: `"nan"` rode through as a NaN delay,
   containers were `str()`-repr'd into the parser. Now only true
   text/finite numbers count, nan/inf ignored, cap 60s kept.
3. Provider `_retry_delay`: garbage attempt crashed `min()`, a
   tampered `retry_base_delay` rode into the sleep. Judged.
4. Coordination lock `_backoff_sleep`: huge attempt overflowed
   `1.5 ** attempt` before `min()` could cap it; garbage crashed.
   Attempt judged/clamped.

## Verification
Guards red 5 -> green 5 (`--noconftest`, high load; CI terminal
decides). Regression retry-sweep + local_scheduler 39 passed, 2
failed pre-existing env (missing tenacity in local venv, same as
retry-check). Ruff F,E9 clean. Stock bad rows read-cleaned, not
rewritten (deletion awaits Hughes). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine.
