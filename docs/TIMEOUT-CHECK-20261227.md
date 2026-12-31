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

## Residual b (2026-12-27)

Scope: llm_support env/budget, gateway uvicorn keep-alive,
gateway models stored timeout, model_config legacy env timeout,
tools_local python_compute timeout, goal task timeout, provider
SSE/NDJSON idle timeout. First batch + sweep/sweep2 not redone.
Probe first.

Defects (authority extended: `timeout_seconds_judged` /
`timeout_seconds_or_none` in `src/common/timeout_value.py`,
numeric text parsed then judged):
1. `JARVIS_LLM_*_TIMEOUT_SECONDS=inf/1e308` read as unbounded
   budget (`join(inf)` hangs); `generate_with_timeout` garbage
   budget crashed `join()`, bool read 1s. Now judged, floors kept.
2. Uvicorn keep-alive: non-dict `timeouts` crashed `.get()`,
   idle `inf` crashed `int()` at startup, huge/bool rode through.
   Now judged or unconfigured; unenforced list non-dict safe.
3. Stored model `timeout` garbage crashed `float()` in the
   saved-model probe; nan/negative/bool rode in. Now judged cap 20s.
4. Legacy `AI_PROVIDER_TIMEOUT=inf/nan/negative/huge` parsed via
   bare `float()` into the stored record. Now judged, default 120s.
5. `python_compute` `int(inf)` raised OverflowError uncaught.
   Now judged (numeric text kept), cap 600s.
6. Goal `task_timeout_seconds` garbage crashed `as_completed`
   and `int()` in the timeout-failure path; inf never timed
   out, 0 read unbounded. None stays opt-in, garbage reads 300s.
7. Provider SSE/NDJSON idle garbage crashed `float()`; inf
   never idle-timed-out. Now judged, 0.5s floor kept.

Verification: guard red 7 then green 7; + first batch 12 passed
(`--noconftest`, high load; terminal state by CI). Regression
llm_support summary guards 15 passed; provider timeout/retry,
goal graph, model_config reds are sparse-tree sidecar/fixture
absences (`src.tasks`, `sidecar/src/server.ts` missing).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, gateway.main live import (sparse cascade).
Stored bad rows read-cleaned only, not rewritten or deleted
(deletion approved by Hughes, needs backup+list+CI-green round).
