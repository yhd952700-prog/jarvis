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

## Continuation b (2026-12-27)

Scope: residual interval/wait surfaces — desktop-control wait,
local interval-chain handlers, audit-backup health interval,
desktop boot-trace interval, execution checkpoint interval.
First batch surfaces not redone. Probe first.

Defects (authority extended: `finite_or_none` / `interval_or_raise`
in `src/common/interval_value.py`):
1. Desktop `wait(seconds)` bare `float()`+sleep: garbage crashed,
   bool read 1s, inf/huge parked the desktop thread forever.
   Service dispatch also bare-float. Now judged [0, 3600],
   garbage neutral ValueError, missing still 0.
2. Six interval-chain handlers (heartbeat/email/bot-patrol/
   task-residual/dispatch-watchdog/routine-triggers) bare
   `float(interval_seconds)`: container/garbage payload crashed,
   inf/huge parked the chain while status read alive. Env path
   had no upper bound either. Now judged, cap 31 days.
3. Audit-backup health `_num` accepted NaN/inf: inf
   `interval_sec` made stale_after inf, ancient backup read
   "ok" forever. Now finite-only; present-but-garbage interval
   reads unknown, never ok.
4. Boot-trace env bare `float()`: inf/huge crashed startup in
   `dump_traceback_later` (OverflowError). Now env authority,
   garbage disables, cap 3600s.
5. `ExecutionEngine(checkpoint_interval=garbage)` stored raw;
   journal refused every checkpoint (warning spam, no watermark
   ever). Now judged at construction, garbage defaults 100.

Verification: guard red first (6 failed), then 6 passed; first
batch guards 5 passed; health/heartbeat regression 28 passed
(`--noconftest`, high load; terminal state by CI); ruff F,E9
clean. Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, live desktop wait. Stored bad rows
read-cleaned only, not rewritten/deleted.
