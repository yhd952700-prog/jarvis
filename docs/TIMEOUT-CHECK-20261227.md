# Timeout check (2026-12-27)

Scope: residual timeout surfaces — resident `wait_stopped`, desktop
`stop_process`/log drain/start-health wait, gateway
`run_reliable_operation`, team approve stored meta timeout.
TTL/clock/lease/heartbeat/scheduler/database/delegate judgement
already covered, not redone. Probe first.

Defects (new sole authority `src/common/timeout_value.py`):
1. `wait_stopped` garbage timeout crashed `asyncio.wait_for`;
   NaN/negative read as instant timeout. Now judged, default 10s.
2. `stop_process` garbage crashed, inf/NaN/huge waited unbounded
   and read graceful, bool read 1s forced kill; log drain join
   garbage crashed. Now judged defaults/caps.
3. `run_reliable_operation`: `retry_on_timeout="false"` retried a
   timed-out operation (shell double-run), bool/str timeout
   accepted, huge timeout overflow masked the result. Now retry
   only true `True`, timeout judged (default 60s, cap 3600s).
4. Team approve stored `meta.timeout` went through bare `float()`
   bypassing delegate judgement. Now `judged_timeout` or default.

Verification: guard red first, then 5 passed (`--noconftest`,
high load; terminal state by CI). Resident/desktop-stop
regression reds are pre-existing sparse-tree sidecar-module
absences, same before/after stash. Unverified: CI terminal,
full conftest, resident old tree, Windows real machine.
Stored bad rows read-cleaned only, not rewritten (deletion
needs Hughes approval).
