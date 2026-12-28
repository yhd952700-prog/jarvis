#!/bin/bash
# Jarvis gateway watchdog (charter decision 2, item 4: kill-before-start).
#
# Ported from the R1 operations watchdog (evidence tree closing/r1/
# run_watchdog.sh, HEAD-era script). The R1 script is operations history:
# it also supervises soak instances (9041/9042) and R1 load runners
# (run_combo.py / drive_main.sh) -- those sections are NOT ported here;
# this script supervises gateway processes only, driven by environment.
#
# Kill-before-start (the item-4 fix) IS implemented in start_gw below and
# was verified against the real extracted function in a sandbox
# (evidence closing/rebuild/sandbox-start-gw/, 11/11 PASS, 2026-12-04):
#   old listener -> SIGTERM -> wait until the process is really gone
#   (up to 60s) -> SIGKILL if still alive (up to 10s) -> verify the port
#   is free -> spawn -> wait ready up to 600s -> verify the listener pid
#   is the spawned pid.
# An earlier DRAFT comment in the R1 script claimed start_gw "only spawns,
# never kills" -- that comment was stale: the kill logic had already landed
# in the code (2026-12-02 manual fix). This port carries the code, not the
# stale comment.
#
# Environment (new Jarvis names first, legacy LiuHao names as fallback,
# same priority as src/common/env_compat.py):
#   JARVIS_HOME          repo root (default: parent of this script's dir)
#   JARVIS_DATA_ROOT     per-instance data dirs live here (default:
#                        $JARVIS_HOME/../jarvis-data; each gateway gets
#                        $JARVIS_DATA_ROOT/gw-<port>)
#   JARVIS_GATEWAY_PORTS space-separated ports (default: "8991 8992 8993")
#   JARVIS_VENV          python binary (default: $JARVIS_HOME/../venv-v6/bin/python)
#   JARVIS_UI2_DIR  ui2 workbench dir (optional; passed through only if set)
#   JARVIS_DATA_DIR / LIUHAO_DATA_DIR  explicit single data dir (overrides
#                        the per-port dir when set -- single-gateway mode)
#   RSS_LIMIT_KB         proactive replacement threshold (default 1258291 ~1.2GiB)
#   WATCHDOG_LOG         log file (default: $JARVIS_DATA_ROOT/watchdog.log)
#
# Source-testable: sourcing this file only defines functions; the main loop
# runs only when executed directly (BASH_SOURCE guard at the bottom).
set -u
JARVIS_HOME="${JARVIS_HOME:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
JARVIS_DATA_ROOT="${JARVIS_DATA_ROOT:-$JARVIS_HOME/../jarvis-data}"
JARVIS_GATEWAY_PORTS="${JARVIS_GATEWAY_PORTS:-8991 8992 8993}"
JARVIS_VENV="${JARVIS_VENV:-$JARVIS_HOME/../venv-v6/bin/python}"
RSS_LIMIT_KB="${RSS_LIMIT_KB:-1258291}"
# Judged (watchdog-check-e): garbage/negative/float/huge RSS limit
# silently disabled proactive replacement or churned a replacement
# every shift. Canonical decimal KB only, else the default; a small
# explicit limit stays (test contract RSS_LIMIT_KB=1).
case "$RSS_LIMIT_KB" in
  ''|*[!0-9]*) RSS_LIMIT_KB=1258291 ;;
  *) if [ "${#RSS_LIMIT_KB}" -gt 12 ]; then RSS_LIMIT_KB=1258291;
     else RSS_LIMIT_KB=$((10#$RSS_LIMIT_KB));
          [ "$RSS_LIMIT_KB" -ge 1 ] || RSS_LIMIT_KB=1258291; fi ;;
esac
WATCHDOG_LOG="${WATCHDOG_LOG:-$JARVIS_DATA_ROOT/watchdog.log}"
mkdir -p "$JARVIS_DATA_ROOT" "$(dirname "$WATCHDOG_LOG")"
log(){ echo "[$(date '+%F %T')] $*" >> "$WATCHDOG_LOG"; }

# Judged port (watchdog-check-e): canonical decimal 1-65535 only.
# Garbage ports traversed gw-<port>.* paths (sample/miss/log/pid),
# injected into the listener grep, and 08991 was a second identity
# for 8991. Echoes the canonical port, or nothing when invalid.
valid_port(){
  case "${1:-}" in ''|*[!0-9]*) return 1 ;; esac
  [ "${#1}" -le 5 ] || return 1
  local n=$((10#$1))
  [ "$n" -ge 1 ] && [ "$n" -le 65535 ] || return 1
  echo "$n"
}

# Death report (Phase 4): every gateway death / planned replacement leaves a
# structured report (schema v1, src/observability/death_report.py) in
# $JARVIS_DATA_ROOT/death-reports, written by the watchdog (never by the
# dying gateway itself). Best-effort: a reporting failure is logged and
# never blocks a replacement -- the gateway must come back up first.
death_report(){
  PYTHONPATH="$JARVIS_HOME${PYTHONPATH:+:$PYTHONPATH}" \
    "$JARVIS_VENV" -m src.observability.death_report write "$@" \
    >>"$WATCHDOG_LOG" 2>&1 \
    || log "death report FAILED for args: $*"
}

# Per-port liveness sample, one JSON file per port, rewritten every shift
# while the gateway is ready: last ready time + RSS + peak RSS. The death
# report reads this file when the process is already gone (/proc is empty),
# so the last heartbeat and the RSS peak survive the death.
# Args: port pid probe-code rss_kb-or-empty
record_gw_sample(){
  local port pid=$2 probe=$3 rss_kb=$4
  port=$(valid_port "$1") || return 1
  "$JARVIS_VENV" - "$JARVIS_DATA_ROOT/gw-$port.sample" "$port" "$pid" "$probe" "$rss_kb" <<'PYEOF' \
    >>"$WATCHDOG_LOG" 2>&1 || log "gateway $port sample write failed (non-fatal)"
import json
import os
import sys
import tempfile
from datetime import datetime, timezone

path, port, pid, probe, rss = sys.argv[1:6]


def judged_int(value, low, high):
    # Exact int (never bool) or canonical decimal text, bounded;
    # anything else reads None instead of crashing the write and
    # leaving a tampered sample in place forever (watchdog-check-e).
    if type(value) is int:
        number = value
    elif type(value) is str and value.isascii() and value.isdigit() \
            and len(value) <= 12:
        number = int(value)
    else:
        return None
    return number if low <= number <= high else None


prev = {}
try:
    with open(path, encoding="utf-8") as fh:
        loaded = json.load(fh)
    if type(loaded) is dict:
        prev = loaded
except Exception:
    prev = {}
rss_kb = judged_int(rss, 0, 1 << 31)
# Stored peak: exact int only -- a text peak is tampered, not a peak.
stored_peak = prev.get("peak_rss_kb")
peak = stored_peak if type(stored_peak) is int \
    and 0 <= stored_peak <= (1 << 31) else 0
if rss_kb is not None:
    peak = max(peak, rss_kb)
probe = probe if type(probe) is str and len(probe) == 3 \
    and probe.isascii() and probe.isdigit() else "000"
sample = {
    "port": int(port),
    "pid": judged_int(pid, 1, 2147483647),
    "at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    "probe": probe,
    "ready": probe == "200",
    "rss_kb": rss_kb,
    "peak_rss_kb": peak or None,
}
# Atomic replace: a death mid-write must not truncate the sample,
# and replace swaps a symlink itself instead of writing through it.
fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path) or ".",
                           prefix=".gw-sample-")
try:
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(sample, fh, allow_nan=False)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)
except BaseException:
    try:
        os.unlink(tmp)
    except OSError:
        pass
    raise
PYEOF
}

# Daemon spawn: double-fork via setsid so the child is reparented to init
# and never holds the watchdog's pipes (2026-11-23 fix: a lingering
# subshell parent used to hang cron pipelines and get the whole run killed).
# Args: logfile pidfile cwd command...
daemon_spawn(){
  local logfile=$1 pidfile=$2 cwd=$3; shift 3
  ( cd "$cwd" && setsid "$@" >>"$logfile" 2>&1 < /dev/null & echo $! > "$pidfile" )
}

# Ready probe: single attempt, 10s timeout. A single timeout never means
# dead (probe_miss counts consecutive misses; see the main loop).
ready(){
  local port
  port=$(valid_port "$1") || return 1
  [ "$(curl -s -o /dev/null -w '%{http_code}' -m 10 "http://127.0.0.1:$port/v1/ready")" = "200" ]
}

port_listener_pid(){
  # Print the pid listening on 127.0.0.1:$1, or nothing.
  local port
  port=$(valid_port "$1") || return 1
  ss -ltnp 2>/dev/null | grep -E "127\\.0\\.0\\.1:$port[[:space:]]" | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2
}

gw_cwd(){
  # Print the cwd of the process listening on 127.0.0.1:$1, or nothing.
  local pid
  pid=$(port_listener_pid "$1")
  [ -n "$pid" ] && readlink "/proc/$pid/cwd" 2>/dev/null
}

gw_rss_kb(){
  # Print the VmRSS (KB) of the process listening on 127.0.0.1:$1, or nothing.
  local pid
  pid=$(port_listener_pid "$1")
  [ -n "$pid" ] && awk '/^VmRSS:/ {print $2}' "/proc/$pid/status" 2>/dev/null
}

gw_proc_for_dir(){
  # Print the pid of a gateway process running with JARVIS_DATA_DIR=$1, or nothing.
  local dir=$1 p
  for p in $(pgrep -f "src.gateway" 2>/dev/null); do
    tr '\0' '\n' 2>/dev/null < "/proc/$p/environ" | grep -qx "JARVIS_DATA_DIR=$dir" && { echo "$p"; return 0; }
    tr '\0' '\n' 2>/dev/null < "/proc/$p/environ" | grep -qx "LIUHAO_DATA_DIR=$dir" && { echo "$p"; return 0; }
  done
  return 1
}

old_gone(){
  # Old process has exited (including zombie state: the kernel has already
  # released the fcntl single-instance lock). Zombie stat carries
  # suffixes (Zs session leader, Z+ foreground); exact "Z" read a
  # zombie as alive and replacement never proceeded (watchdog-check-e).
  ! kill -0 "$1" 2>/dev/null && return 0
  case "$(ps -o stat= -p "$1" 2>/dev/null | tr -d ' ')" in
    Z*) return 0 ;;
    *) return 1 ;;
  esac
}

probe_miss(){
  # Consecutive probe-failure count for a port, persisted in the data root
  # (survives restarts). Any ready resets it; a replacement resets it.
  # Judged (watchdog-check-e): the persisted count is file content and
  # must never reach bash arithmetic unjudged -- port[$(cmd)] executed
  # the command, garbage crashed the count (defer forever), negative
  # deferred for many shifts, 08/010 read octal. Canonical decimal
  # only; anything else restarts the count at this miss.
  local port miss file
  port=$(valid_port "$1") || return 1
  file="$JARVIS_DATA_ROOT/gw-$port.miss"
  [ -L "$file" ] && rm -f "$file"
  miss=$(cat "$file" 2>/dev/null || echo 0)
  case "$miss" in
    ''|*[!0-9]*) miss=0 ;;
    *) if [ "${#miss}" -gt 6 ]; then miss=999999;
       else miss=$((10#$miss)); fi ;;
  esac
  miss=$((miss + 1))
  [ "$miss" -gt 999999 ] && miss=999999
  echo "$miss" > "$file"
  echo "$miss"
}

gw_data_dir(){
  # Per-instance data dir for a port (explicit single-dir env overrides).
  local port=$1
  if [ -n "${JARVIS_DATA_DIR:-}" ]; then echo "$JARVIS_DATA_DIR"; return 0; fi
  if [ -n "${LIUHAO_DATA_DIR:-}" ]; then echo "$LIUHAO_DATA_DIR"; return 0; fi
  echo "$JARVIS_DATA_ROOT/gw-$port"
}

start_gw(){
  local port dir=$2 reason=${3:-planned replacement}
  port=$(valid_port "$1") || return 1
  local old_pid new_pid load1 probe _deadline kill_signum kill_name
  local old_cmdline old_cwd old_started old_started_iso
  old_pid=$(port_listener_pid "$port")
  if [ -n "$old_pid" ]; then
    # Snapshot the old process BEFORE killing it: once it is gone /proc is
    # empty, and the death report below needs command / cwd / start time.
    old_cmdline=$(tr '\0' ' ' < "/proc/$old_pid/cmdline" 2>/dev/null || true)
    old_cwd=$(readlink "/proc/$old_pid/cwd" 2>/dev/null || true)
    old_started=$(stat -c %Y "/proc/$old_pid" 2>/dev/null || true)
    old_started_iso=""
    [ -n "$old_started" ] && old_started_iso=$(date -u -d "@$old_started" '+%Y-%m-%dT%H:%M:%SZ' 2>/dev/null || true)
    kill_signum=15
    kill_name="SIGTERM"
    # Old listener exists: stop it BEFORE spawning, or the new process is
    # rejected by the gateway single-instance guard and the pidfile ends up
    # pointing at a dead pid while the log claims a restart (2026-11-24).
    # Load gate (main-agent ruling): a probe that still returns HTTP status
    # (even 503) means the old process is alive-but-slow, and load1 > 12
    # means replacement waits for the load to fall; probe 000 (old process
    # no longer serves HTTP) always replaces -- waiting cannot heal it.
    probe=$(curl -s -o /dev/null -w '%{http_code}' -m 10 "http://127.0.0.1:$port/v1/ready")
    load1=$(awk '{print $1}' /proc/loadavg)
    if [ "$probe" != "000" ] && awk -v l="$load1" 'BEGIN{exit !(l > 12)}'; then
      log "gateway $port REPLACE DEFERRED: old listener pid=$old_pid alive-but-slow (probe=$probe), load1=$load1 > 12; waiting for load to fall"
      return 1
    fi
    kill "$old_pid" 2>/dev/null
    # Race fix (2026-11-24 field test): a stalled old process closes its
    # listening port quickly after SIGTERM but exits late, still holding
    # the data dir's fcntl single-instance lock. Spawning before it really
    # exits gets the new process rejected by the guard. Wait for the
    # process itself to be gone, not just for the port to go quiet.
    for i in $(seq 1 30); do old_gone "$old_pid" && break; sleep 2; done
    if ! old_gone "$old_pid"; then
      kill -9 "$old_pid" 2>/dev/null
      kill_signum=9
      kill_name="SIGKILL"
      for i in $(seq 1 5); do old_gone "$old_pid" && break; sleep 2; done
    fi
    if ! old_gone "$old_pid"; then
      log "gateway $port REPLACE FAILED: old listener pid=$old_pid still alive after TERM+KILL (60s+10s)"
      return 1
    fi
    if [ -n "$(port_listener_pid "$port")" ]; then
      log "gateway $port REPLACE FAILED: port $port still held after old pid=$old_pid exited"
      return 1
    fi
    log "gateway $port old listener pid=$old_pid stopped"
    # Planned graceful restart (checkpoint + SIGTERM, escalated to SIGKILL
    # only if the old process ignored TERM): leave a death report marked
    # planned, with the replacement reason as the cause.
    death_report --kind gateway --name "gw-$port" --pid "$old_pid" \
      --command "$old_cmdline" --cwd "$old_cwd" --started-at "$old_started_iso" \
      --planned --reason "$reason" --killed-by "run_watchdog (start_gw $kill_name)" \
      --signal "$kill_signum" --signal-name "$kill_name" \
      --log-file "$JARVIS_DATA_ROOT/gw-$port.log" \
      --sample-file "$JARVIS_DATA_ROOT/gw-$port.sample" \
      --rss-limit-kb "$RSS_LIMIT_KB" --writer run_watchdog
  fi
  # AUDIT_DB_PATH (Hughes 2026-11-25 03:22 PT): a watchdog-started gateway
  # must carry the per-instance audit path, or the checkpointer stays off
  # and the audit chain keeps its gap. Value = instance data dir/audit_store.db.
  local env_args=(env HOST=127.0.0.1 PORT=$port LIUHAO_PORT_AUTO_SWITCH=0
    JARVIS_DATA_DIR="$dir" AUDIT_DB_PATH="$dir/audit_store.db" TMPDIR="${TMPDIR:-/tmp}")
  if [ -n "${JARVIS_UI2_DIR:-}" ]; then
    env_args+=(JARVIS_UI2_DIR="$JARVIS_UI2_DIR")
  fi
  daemon_spawn "$JARVIS_DATA_ROOT/gw-$port.log" "$JARVIS_DATA_ROOT/gw-$port.pid" "$JARVIS_HOME" \
      "${env_args[@]}" "$JARVIS_VENV" -m src.gateway
  new_pid=$(cat "$JARVIS_DATA_ROOT/gw-$port.pid")
  # Ready wait is wall-clock (600s): curl fails instantly while the port is
  # not listening, so counting attempts would burn out in ~37s and misjudge
  # a starting gateway as failed (2026-11-26 field test: both processes
  # became ready only after the wait). A timeout is not a failure -- the
  # new process keeps starting in the background and the next shift re-checks.
  _deadline=$((SECONDS + 600))
  while [ "$SECONDS" -lt "$_deadline" ]; do ready $port && break; sleep 5; done
  if ready $port; then
    # Verify the listener really is the new process (never trust the pidfile
    # alone -- a stale pidfile caused the 2026-11-24 false-"restarted" logs).
    if [ "$(port_listener_pid "$port")" = "$new_pid" ]; then
      log "gateway $port REPLACED ok: old=${old_pid:-none} new=$new_pid ready=200"
    else
      log "gateway $port REPLACE UNCERTAIN: ready=200 but listener pid=$(port_listener_pid "$port") != spawned pid=$new_pid"
    fi
  else
    log "gateway $port REPLACE UNCERTAIN: spawned pid=$new_pid not ready after ~10 min (old=${old_pid:-none}); process may still be starting, next shift re-checks"
    return 1
  fi
}

ensure_root(){
  local port cfg
  port=$(valid_port "$1") || return 1
  cfg=$(curl -s -m 10 "http://127.0.0.1:$port/v1/auth/config")
  case "$cfg" in
    *'"root_account_exists":true'*|*'"root_account_exists": true'*) : ;;
    *)
      curl -s -m 15 -X POST "http://127.0.0.1:$port/v1/accounts/register" \
        -H 'Content-Type: application/json' \
        -d '{"principal":"auditroot","password":"audit-pass-1234","display_name":"审计机主"}' > /dev/null
      log "gateway $port auditroot re-registered (registry heal)" ;;
  esac
}

main(){
  local port dir cur_cwd rss_kb misses _dr_args _old_pid_file _seen=" " _raw_port
  for _raw_port in $JARVIS_GATEWAY_PORTS; do
    # Judged (watchdog-check-e): invalid ports skipped, canonical
    # duplicates (8991 / 08991) supervised once, never twice.
    port=$(valid_port "$_raw_port") || { log "gateway port skipped (invalid)"; continue; }
    case "$_seen" in *" $port "*) continue ;; esac
    _seen="$_seen$port "
    dir=$(gw_data_dir "$port")
    if ready $port; then
      rm -f "$JARVIS_DATA_ROOT/gw-$port.miss"
      # Liveness sample for the death report: last ready time + RSS + peak.
      record_gw_sample "$port" "$(port_listener_pid "$port")" "200" "$(gw_rss_kb "$port")"
      # Stale-package check (2026-11-26 ruling): a healthy old-package
      # gateway never migrates by itself -- check the listener's cwd every
      # shift and replace one running the wrong tree.
      cur_cwd=$(gw_cwd $port)
      if [ -n "$cur_cwd" ] && [ "$cur_cwd" != "$JARVIS_HOME" ]; then
        log "gateway $port on stale package $cur_cwd -- replacing with $JARVIS_HOME"
        start_gw $port "$dir" "stale_package: $cur_cwd"
        ready $port && ensure_root $port
      else
        ensure_root $port
      fi
      # Proactive RSS replacement (2026-11-27 ruling): under load a gateway
      # inflates toward the 2GB death line in ~30-60 min; replace above
      # 1.2GB now instead of dying between shifts and burning rows.
      if ready $port; then
        rss_kb=$(gw_rss_kb $port)
        if [ -n "$rss_kb" ] && [ "$rss_kb" -gt "$RSS_LIMIT_KB" ]; then
          log "gateway $port RSS ${rss_kb}KB (>$RSS_LIMIT_KB KB ~1.2GB) -- replacing proactively (ruling 2026-11-27)"
          start_gw $port "$dir" "rss_limit: ${rss_kb}KB > ${RSS_LIMIT_KB}KB"
          rm -f "$JARVIS_DATA_ROOT/gw-$port.miss"
          ready $port && ensure_root $port
        fi
      fi
    else
      # Dead process replaces immediately (2026-11-26 ruling): no listener
      # and no process is truly dead -- waiting cannot heal it, and there
      # is no churn risk. No listener but a process still alive = stuck
      # (holding the single-instance lock): follow the slow-probe 2-miss rule.
      if [ -z "$(port_listener_pid "$port")" ] && [ -z "$(gw_proc_for_dir "$dir")" ]; then
        log "gateway $port dead (no listener, no process) -- replacing immediately (ruling 2026-11-26)"
        # Death report for the already-gone process: pid from the pidfile
        # (best available), heartbeat + RSS peak from the sample file,
        # log tail from the gateway log. Not planned; diagnosis uses the
        # sample (probable OOM-kill when the peak nears the RSS limit).
        _dr_args=(--kind gateway --name "gw-$port"
          --reason "gateway dead: no listener, no process"
          --log-file "$JARVIS_DATA_ROOT/gw-$port.log"
          --sample-file "$JARVIS_DATA_ROOT/gw-$port.sample"
          --rss-limit-kb "$RSS_LIMIT_KB" --writer run_watchdog)
        _old_pid_file=$(cat "$JARVIS_DATA_ROOT/gw-$port.pid" 2>/dev/null || true)
        # Judged pidfile: garbage crashed death_report argparse and
        # the report was lost (watchdog-check-e).
        case "$_old_pid_file" in
          ''|*[!0-9]*) : ;;
          *) [ "${#_old_pid_file}" -le 10 ] && \
               _dr_args+=(--pid "$((10#$_old_pid_file))") ;;
        esac
        death_report "${_dr_args[@]}"
        start_gw $port "$dir"
        rm -f "$JARVIS_DATA_ROOT/gw-$port.miss"
        ready $port && ensure_root $port
      else
        misses=$(probe_miss $port)
        if [ "$misses" -ge 2 ]; then
          log "gateway $port probe miss $misses/2 consecutive -- replacing (was deferred at 1/2)"
          start_gw $port "$dir" "probe_miss_2: ready probe failed twice"
          rm -f "$JARVIS_DATA_ROOT/gw-$port.miss"
          ready $port && ensure_root $port
        else
          log "gateway $port probe miss $misses/2 -- deferring replacement (alive-but-slow suspected)"
        fi
      fi
    fi
  done
  log "heartbeat ports=$JARVIS_GATEWAY_PORTS"
}

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
  main "$@"
fi
