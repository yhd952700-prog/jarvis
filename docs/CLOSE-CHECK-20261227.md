# Close check 2026-12-27

Residual close surfaces judged fail-closed via sole authority
`src/common/close_value.py` (flag delegates to
`restart_value.judged_flag`, close callable to
`shutdown_value.close_callable_or_none`). Shutdown/halt/stop/
cancel/interrupt/estop/timeout/signal/watch/monitor/supervisor/
reload/refresh/exit/quit covered surfaces not redone; probe first.

True defects fixed:
1. HTTP stream `_closed="false"` faked closed (client/stream
   never closed); garbage client/stream crashed close. Only
   real True is closed, garbage handles skipped.
2. Company-space/idempotency/lease store close crashed on
   garbage/None connection (and garbage lease lock). Reference
   cleared first, only real close callable called.
3. Failover close crashed on garbage provider list, iterated
   text providers, logged provider repr (secret fields).
   True list only, distinct handles once, no echo.
4. Browser session close crashed on garbage `_pages`, iterated
   text pages; bot handle `_closed="false"` faked closed and
   garbage executor/session crashed. Judged pages/handles.
5. Desktop log capture close/write/drain crashed on garbage
   lock/writer/thread. Judged lock/thread/writer.
6. Jarvis close crashed on garbage retired-provider list/lock;
   provider close errors logged exception text verbatim.
   Judged list/lock, log type name only.

Guards `tests/test_close_check_20261227.py` red 6 -> green 6;
regression http-authority + guards 13 passed, failover guards
5 red pre-existing local env (`error_types` missing under
`--noconftest`, high load; terminal state by CI); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine. Stock bad rows not rewritten (deletion
needs Hughes approval).
