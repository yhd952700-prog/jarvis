# WATCHDOG-CHECK-E 20261228

Scope: watchdog residual new shapes -- shell watchdog
(scripts/run_watchdog.sh) and MemoryWatchdog marker/status.
watchdog first/c/d, watch a-c, pressure, heartbeat judged
surfaces not redone. Probe first (temp dir, fake values).
Shell judgement stays in the script (valid_port + canonical
decimal counts); marker write delegates atomic_write authority,
marker/data-dir path judgement delegates watch_value.

## True defects fixed
1. Tampered gw-<port>.miss content reached bash arithmetic:
   ``port[$(cmd)]`` executed the command, garbage crashed
   probe_miss (replacement deferred forever), negative deferred
   for many shifts, 08/010 read octal, expressions rode. Count
   now canonical decimal only (invalid restarts at this miss,
   capped), miss symlink never written through.
2. Garbage ports traversed gw-<port>.* paths (sample/miss/log/
   pid), injected into the listener grep, 08991 was a second
   identity for 8991 supervised twice. valid_port canonical
   1-65535 gates ready/listener/sample/probe_miss/start_gw/
   ensure_root; main skips invalid and dedupes canonical.
3. Garbage/negative/float/huge RSS_LIMIT_KB silently disabled
   proactive replacement or churned one every shift. Canonical
   decimal KB only, else default; explicit small limit stays.
4. Zombie stat Zs/Z+ read not-gone (exact "Z" only): old
   listener never counted exited, replacement never proceeded.
   Any Z* stat is gone.
5. Tampered sample peak (text/list/Infinity/huge) froze the
   sample write or poisoned peak forever; garbage pid/rss
   crashed the write leaving a stale sample; sample symlink
   written through; write was truncating, not atomic. Stored
   peak exact bounded int only, pid/rss/probe judged, atomic
   replace (symlink swapped, never followed). Garbage pidfile
   crashed death_report argparse and lost the report; pidfile
   judged before --pid.
6. MemoryWatchdog marker symlink written through, tampered
   _marker_path and secret/alias JARVIS_DATA_DIR rode verbatim
   into the marker path, status enabled hardcoded True. Marker
   path re-judged at write, data dir judged with fallback,
   atomic_write_json replace, status reports watchdog_enabled().

## Verification
Guard tests/test_watchdog_check_e_20261228.py red 6 -> green 6.
Narrow regression watchdog e/d/c/first + watch-c 39 passed,
run_watchdog script source+sample 2 passed (--noconftest
under load; CI terminal is the final word). Ruff F,E9 clean,
bash -n clean. Premerge script not in tree, not run, stated
honestly. Tests zero deleted.

Residual: stored bad rows not rewritten or deleted (Hughes
approved deletion needs backup+list+CI green round, not done
here). ensure_root auditroot registration contract untouched.
Deployment: invalid ports skipped with a log line, garbage
RSS_LIMIT_KB falls back to default, tampered miss/sample state
self-heals on the next shift. Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, real
gateway replacement under load.
