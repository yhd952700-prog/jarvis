# WATCH-CHECK 20261227

Scope: watchdog/monitor residual surfaces -- MemoryWatchdog
(src/gateway/memory_watchdog.py) + DiskPressureMonitor/probe_write
(src/common/disk_pressure.py) + shared StoppableThreadMixin lifecycle.
Monitor/competitor-watch/supervisor/interval/parent-watch judged
surfaces not redone; TS disk-full judgement untouched. Probe first.
New sole authority src/common/watch_value.py (interval delegates
interval_value, bytes delegates memory_value).

## True defects fixed
1. Disk constructor garbage: container probe_dir crashed, NaN/string
   interval rode into probe loop, string/bool confirm crashed,
   string min_free crashed status, non-callable probe_fn read as
   probe failure and flipped degraded. All judged; non-callable
   probe/callbacks read default/None, tampered probe_fn reads ok.
2. Tampered disk state: _degraded="false" read degraded (fake
   degraded), string streaks/transitions crashed check_once,
   container last_probe_error rode into health status, string
   min_free/interval crashed status. Flags only real True, counts
   judged, error text bounded text-or-None, status fully judged.
3. probe_write garbage dir/min_free crashed; set_disk_monitor
   garbage poisoned singleton (disk_status degraded-unknown,
   reset crashed). Garbage dir neutral ValueError, min_free judged,
   garbage monitor ignored, reset guards instance.
4. Memory tampered state: _restarted="false" blocked restart
   forever (restart-pending fake), string restart samples /
   last_flush crashed check_once, tampered thresholds/last_action/
   last_rss/interval crashed or rode status. All judged; callbacks
   callable-guarded.
5. Thread lifecycle: tampered interval/_stop/_thread crashed
   stop/probe-loop wait. Judged interval wait/join, Event/Thread
   instance guards, stop-event rebuilt on spawn.

## Verification
Guard tests/test_watch_check_20261227.py red 8 -> green 8.
Regression disk-pressure fullmarks + guard 21 passed
(--noconftest under load; w2 startup collection red is pre-existing
missing error_types env). Ruff F,E9 clean. CI terminal final word.

Residual: stored bad rows read-cleaned not rewritten (deletion
needs Hughes); CI terminal / full conftest / resident old tree /
Windows real machine unverified.

## 续批 b (20261227): dual watch/monitor contracts

Scope: dual-engine competitor-watch + opinion-monitor judgement
contracts (envelope/build/unwrap/client/sidecar/judge). Watch
first batch, monitor/opinion/mlops, watchdog judged surfaces not
redone; TS judgement untouched. Probe first. Judgement extends
sole authority src/common/watch_value.py (judged_watch_space/
method/params, watch_error_parts, delegating failure_value).

## True defects fixed

1. Envelope: container space repr (secret included) rode into
   IPC, astronomical space accepted. Bounded single token only,
   garbage reads global_legacy.
2. Build: unhashable method crashed, unknown method echoed,
   bare-string params crashed, secret-named params rode into
   IPC, garbage/huge space rode. All judged fail-closed neutral;
   boolean fact flags (has_password/refuse_credentials) survive
   cleaning (facts, not secrets).
3. Unwrap: non-mapping response crashed, container error
   name/message repr echoed, refusal params secret rode.
   Neutral judged parts; true TS refusal still typed.
4. Client/sidecar: transport and sidecar exception text echoed
   (secret included), garbage sidecar envelope crashed/rode,
   non-mapping outcome crashed. Type-name only, garbage envelope
   zero-touch sidecar, malformed outcome fail-closed.

## Verification

Guard tests/test_watch_check_b_20261227.py red 10 -> green 10.
Regression guard + watch first batch 18 passed (--noconftest
under load; dual resident tests need conftest injection, sparse
tree collection red is pre-existing env, stash-proven same red).
Ruff F,E9 clean. CI terminal final word.

Residual: stored bad rows read-cleaned not rewritten/deleted
(Hughes approved deletion, needs backup+list+CI-green round,
not deleted here); CI terminal / full conftest / resident old
tree / Windows real machine / real sidecar unverified.
