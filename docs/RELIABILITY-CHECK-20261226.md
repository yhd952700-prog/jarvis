# RELIABILITY-CHECK 2026-12-26

Scope: `src/reliability/self_heal.py` + `tracing.py` residual.
Circuit/failover/resilience/uptime/metrics/checkpoint/chaos/
deletion/journal already covered, not redone. Probe first.

New sole shape authority `src/common/reliability_value.py`.

Defects fixed:
1. Bare-string `auto_restart_states="down"` substring-matched
   state `"d"` and restarted. Now a bare string is one state;
   garbage states never auto-restart.
2. Raising estop probe crashed the watchdog; `"false"` blocked
   restarts. Now only real True blocks; unreadable estop fails
   closed (no blind restart, no crash).
3. NaN clock emptied restart history each round, budget never
   exhausted (6/6 restarts). Garbage clock reads budget-exhausted.
4. Container state/detail/pid/counts rode verbatim (repr/token)
   into report/ops ledger; detail unbounded. Now judged state,
   bounded single-line detail, judged pid/counts; probe/restart
   errors report type only.
5. Unhashable component id / garbage components crashed
   check_once. Now skipped/judged, components capped.
6. Span attributes bare string crashed; container span/tracer
   names and non-string keys crashed enter/exit; NaN/inf/
   unbounded-list values fed OTel; container attributes repr'd
   into structured log. Now judged names/keys/values, log carries
   judged attributes only (containers stay local per contract).

Guard: tests/test_reliability_check_20261226.py red 6 -> green 6.
Residual: stored bad rows not rewritten (deletion Hughes批).
Unverified: CI terminal, full conftest, resident old tree.
