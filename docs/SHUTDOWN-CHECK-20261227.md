# Shutdown check 2026-12-27

Residual shutdown surfaces judged fail-closed via sole authority
`src/common/shutdown_value.py` (timeout delegated to
`timeout_value`). Halt/stop/cancel/interrupt/estop/timeout/
signal/watch/monitor/supervisor/reload/refresh covered surfaces
not redone; probe first.

True defects fixed:
1. Plugin auto-start stop crashed on garbage timeout / tampered
   thread handle; string timeout honoured, inf could hang join.
   Judged timeout (default 5s, cap 60s); garbage thread reads
   not-stopped, never proved stopped.
2. NetworkBus shutdown crashed on garbage adapter registry and
   logged adapter close errors verbatim. Registry judged dict,
   garbage adapters skipped, errors log type name only.
3. Desktop runner accepted garbage host/port/app into uvicorn
   (container host, bool/99999/string port) and crashed on
   garbage log_config; stdin watch crashed on garbage server
   handle. Judged host/port/app/log_config rejected pre-uvicorn;
   watch never crashes.
4. LifecycleManager shutdown reported stopped without closing
   anything, even for a garbage application. Now closes the
   metrics repository; garbage/failed close reads unknown/error
   (type name only), never stopped.
5. Browser close-all: one garbage/raising session blocked
   closing every other session; close-bot crashed on garbage
   session. Garbage skipped/popped-not-proved, rest still close.

Guards `tests/test_shutdown_check_20261227.py` red 6 -> green 6.
Regression guards+plugin-auto-start+runtime-baseline+network
53 passed (`--noconftest` high load, AUDIT_DB_PATH set for
plugin file; terminal by CI); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine. Stock bad rows not rewritten (deletion
needs Hughes approval).
