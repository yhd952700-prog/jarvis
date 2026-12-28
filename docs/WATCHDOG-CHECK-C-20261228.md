# WATCHDOG-CHECK-C 20261228

Scope: watchdog residual surfaces. watchdog first batch
(dispatch watchdog_scan / parent_watch / metrics beat /
dispatch watchdog poll audit), watch a-c (MemoryWatchdog /
DiskPressure / StoppableThread / dual watch contracts) and
pressure judged surfaces not redone. Probe first (temp dir).

## True defects fixed
1. Local scheduler poll audits echoed exception text
   (secret-riding) into the audit ledger: task_residual
   (registered residual from watchdog first batch),
   retention_daily, memory_sleep_daily, and daily_backup
   deferred reason. All four now record the exception type
   name only, same as the dispatch watchdog poll precedent.
   Jobs still raise / defer exactly as before.
2. Bot patrol estop_fn raising or non-callable crashed the
   whole patrol round before any bot was assessed (doc:
   never throws to the scheduler). Unreadable estop now
   fails closed (estop_active=True, no blind restart, same
   as self-heal watchdog) and the round completes; a real
   False still opens the round.

## Verification
Guard tests/test_watchdog_check_c_20261228.py red 6 -> green 7.
Narrow regression labelled --noconftest under load; CI terminal
is the final word. Ruff F,E9 clean.

Residual: stored bad rows not rewritten or deleted (Hughes
approved deletion needs backup+list+CI green round, not done
here). Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real scheduler/patrol in gateway.
