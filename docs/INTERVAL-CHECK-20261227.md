# Interval check (2026-12-27)

Scope: residual interval surfaces — provider stream-coalesce window,
parent-process watch, upgrade lock-release/health-probe waits,
startup-probe health interval, desktop SSE frame interval.
Scheduler/TTL/heartbeat/lease/clock/timeout/workflow interval
judgement already covered, not redone. Probe first.

Defects (new sole authority `src/common/interval_value.py`):
1. `_coalesce_stream` garbage interval crashed `float()`; string/bool
   accepted, NaN/inf coalesced until char cap/end. Now judged,
   default 40ms, finite <= 0 still disables (documented).
2. `watch_parent` garbage/NaN/negative interval killed the watch
   thread silently (psutil TypeError/ValueError), so the gateway
   would orphan. Now judged, default 2s, floor 0.05s.
3. Upgrade `wait_for_lock_release`/`probe_gateway_health` garbage
   interval crashed `time.sleep` (str/container/NaN/negative/inf),
   bool read 1s. Now judged defaults 0.25s/0.5s, cap 60s.
4. Startup-probe `health_probe_interval_seconds` bare `float()` +
   `max()` clamp: garbage crashed, NaN slept invalid. Now judged,
   default 0.25s, floor 0.05s.
5. Desktop SSE `_sse_frames` bare `int(interval_ms)`: container/
   NaN/inf crashed the stream. Now judged ms, valid numbers clamp
   [200, 10000] (existing contract), garbage reads 1000ms.

Verification: guard red first (5 failed), then 5 passed
(`--noconftest`, high load; terminal state by CI); single-instance
regression 5 passed; ruff F,E9 clean. Unverified: CI terminal,
full conftest, resident old tree, Windows real machine, live SSE
stream. Stored bad rows read-cleaned only, not rewritten (deletion
needs Hughes approval).
