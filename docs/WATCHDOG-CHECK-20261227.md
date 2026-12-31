# WATCHDOG-CHECK 20261227

Scope: watchdog residual surfaces -- dispatch watchdog_scan
(integrations/paperclip/task_dispatch.py), parent_watch
(common/parent_watch.py), gateway metrics watchdog beat
(gateway/health.py), dispatch watchdog poll audit
(tasks/local_handlers.py). watch-check (MemoryWatchdog/
DiskPressure/StoppableThread) and heartbeat-b
(LoopStallWatchdog) judged surfaces not redone. Probe first.
Judgement extends sole authority src/common/watch_value.py
(judged_parent_pid, WATCHDOG_LEASE_MAX_EPOCH); view text
delegates dispatch_value, beat/threshold delegate
heartbeat_value.

## True defects fixed
1. Tampered lease rows pinned live claims forever: text/inf/
   astronomical lease_expires_at never matched ``< now`` in
   SQLite type ordering, so watchdog never reclaimed the slot.
   Scan now also reclaims non-numeric or past-2100 leases (a
   real lease is heartbeat + at most one day); fresh claims
   untouched, repeat scan idempotent.
2. Expired entries echoed tampered repr rows (claim/agent id
   secret repr) into the scan return and the poll audit
   claim_ids. Entries now judged view text like _claim_view.
3. parent_watch garbage pid: bool True watched pid 1,
   negative/string/container/float/huge pid crashed the watch
   thread (ValueError/TypeError not psutil.Error), non-callable
   on_exit crashed instead of stopping the server. Pid judged
   real int [1, 2^31-1] (env same), garbage reads no-watch;
   on_exit failure/non-callable falls back to server stop.
4. Metrics watchdog beat/threshold: non-dict beat crashed
   .get, container threshold crashed float(), inf threshold
   and container status/age/at rode the response. Beat judged
   (status whitelist ok/stalled/unknown, age/threshold via
   heartbeat_value, at via judged view text); gateway degraded
   reads the judged status.
5. Dispatch watchdog poll audit echoed exception text
   (secret-riding); now type name only, same as sibling polls.

## Verification
Guard tests/test_watchdog_check_20261227.py red 11 -> green 13.
Regression paperclip-watchdog wiring + watch-check +
heartbeat-b + interval-check 23 passed (--noconftest under
load; CI terminal final word). Ruff F,E9 clean.

Residual: stored bad rows read-cleaned/reclaimed not rewritten
or deleted (Hughes approved deletion needs backup+list+CI
green round); task_residual poll still echoes exception text
(same pattern, outside this scope). Unverified: CI terminal,
full conftest, resident old tree, Windows real machine, real
parent-process death on Windows.
