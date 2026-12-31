# Exit check 2026-12-27

Residual exit surfaces judged fail-closed via sole authority
`src/common/exit_value.py` (exit-code judgement delegates to
`broker_value`). Stop/cancel/interrupt/estop/timeout/signal/
watch/monitor/supervisor/halt/shutdown/restart/reload covered
surfaces not redone; probe first.

True defects fixed:
1. Gateway failure classification crashed on text/container exit
   codes, read `True`/`1.0` as interpreter failure, crashed on
   container log text, and echoed container root/missing-file
   reprs into the error page. Garbage exit reads unknown (never
   timeout/interpreter), text/path judged, no echo.
2. Terminal runner garbage result (exit code, `timed_out="false"`,
   output containers, inf duration, spoofed identity/secret
   fields) rode into session history. Only fixed judged fields
   survive.
3. jcode garbage rc rode into the result `exit_code` even though
   success already failed closed. Result code judged, None if
   garbage.
4. Desktop `stop_process` tampered poll/returncode proved
   stopped with a container exit code; garbage wait/kill/stdin
   crashed. Only a judged exit code proves stopped.

Guards `tests/test_exit_check_20261227.py` red 6 -> green 6;
regression startup-gate + jcode 62 passed (`--noconftest`, high
load; terminal state by CI); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine. Stock bad rows not rewritten (deletion
needs Hughes approval).
