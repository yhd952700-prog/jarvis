"""Tests for scripts/run_watchdog.sh (charter decision 2, item 4).

The kill-before-start behaviour is verified against the real script
functions in a sandbox: a dummy HTTP server stands in for a gateway,
daemon_spawn is stubbed to spawn the same dummy, and start_gw must kill
the old listener before the new one takes over (the 2026-11-24 defect
was: spawn-only, single-instance guard rejects the new process, pidfile
points at a dead pid, log still claims "(re)started").
"""

import json
import os
import subprocess
import textwrap

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "scripts", "run_watchdog.sh")
FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "dummy_ready_server.py")
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PORT = 18993
PORT2 = 18994


def _run_bash(script: str, env: dict, timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["bash", "-c", script],
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def test_source_loads_functions_without_running_main(tmp_path):
    """Sourcing the script defines functions only; main() does not run."""
    env = {
        "JARVIS_DATA_ROOT": str(tmp_path),
        "WATCHDOG_LOG": str(tmp_path / "watchdog.log"),
    }
    proc = _run_bash(
        f'source "{os.path.abspath(SCRIPT)}"; declare -F start_gw main ready port_listener_pid old_gone probe_miss',
        env,
    )
    assert proc.returncode == 0, proc.stderr
    names = proc.stdout.split()
    for fn in ("start_gw", "main", "ready", "port_listener_pid", "old_gone", "probe_miss"):
        assert fn in names, proc.stdout
    assert not os.path.exists(tmp_path / "watchdog.log")


def test_start_gw_kill_before_start(tmp_path):
    """Old listener is killed; new pid takes over; listener pid == spawned pid."""
    driver = textwrap.dedent(f"""
        set -u
        export JARVIS_DATA_ROOT="{tmp_path}"
        export JARVIS_HOME="{tmp_path}"
        export JARVIS_VENV="python3"
        export WATCHDOG_LOG="{tmp_path}/watchdog.log"
        source "{os.path.abspath(SCRIPT)}"
        daemon_spawn(){{
          local logfile=$1 pidfile=$2; shift 2
          local port="" a
          for a in "$@"; do case "$a" in PORT=*) port=${{a#PORT=}};; esac; done
          nohup python3 "{os.path.abspath(FIXTURE)}" "$port" >"{tmp_path}/dummy-$port.log" 2>&1 &
          echo $! > "$pidfile"
        }}
        nohup python3 "{os.path.abspath(FIXTURE)}" {PORT} >"{tmp_path}/dummy-old.log" 2>&1 &
        OLD_PID=$!
        sleep 2
        [ "$(port_listener_pid {PORT})" = "$OLD_PID" ] || {{ echo "old listener not found"; exit 1; }}
        # Load gate: start_gw defers (rc=1) while load1 > 12; retry until it
        # goes through instead of failing on a busy host.
        OK=0
        for attempt in 1 2 3 4 5 6 7 8 9 10 11 12; do
          if start_gw {PORT} "{tmp_path}/data"; then OK=1; break; fi
          grep -q "REPLACE DEFERRED" "{tmp_path}/watchdog.log" || {{ echo "start_gw failed (not deferred)"; exit 1; }}
          sleep 10
        done
        [ "$OK" = "1" ] || {{ echo "start_gw never succeeded"; exit 1; }}
        NEW_PID=$(cat "{tmp_path}/gw-{PORT}.pid")
        sleep 1
        kill -0 $OLD_PID 2>/dev/null && {{ echo "old pid still alive"; exit 1; }}
        [ "$(port_listener_pid {PORT})" = "$NEW_PID" ] || {{ echo "listener != spawned pid"; exit 1; }}
        grep -q "REPLACED ok: old=$OLD_PID new=$NEW_PID" "{tmp_path}/watchdog.log" || {{ echo "no REPLACED ok line"; exit 1; }}
        kill "$NEW_PID" 2>/dev/null; sleep 2
        start_gw {PORT} "{tmp_path}/data" || {{ echo "fresh start_gw rc=$?"; exit 1; }}
        NEW2_PID=$(cat "{tmp_path}/gw-{PORT}.pid")
        [ "$(port_listener_pid {PORT})" = "$NEW2_PID" ] || {{ echo "fresh listener != spawned pid"; exit 1; }}
        grep -q "REPLACED ok: old=none new=$NEW2_PID" "{tmp_path}/watchdog.log" || {{ echo "no fresh REPLACED ok line"; exit 1; }}
        kill "$NEW2_PID" 2>/dev/null
        echo SANDBOX_OK
    """)
    proc = _run_bash(driver, {})
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "SANDBOX_OK" in proc.stdout


# -- 死亡报告（Phase 4）---------------------------------------------------------
def test_record_gw_sample_tracks_peak_and_ready(tmp_path):
    """每班采样文件记 last ready + RSS + 峰值；RSS 回落后峰值不回落。"""
    driver = textwrap.dedent(f"""
        set -u
        export JARVIS_DATA_ROOT="{tmp_path}"
        export JARVIS_HOME="{tmp_path}"
        export JARVIS_VENV="python3"
        export WATCHDOG_LOG="{tmp_path}/watchdog.log"
        source "{os.path.abspath(SCRIPT)}"
        record_gw_sample {PORT} 1111 200 5000
        record_gw_sample {PORT} 1111 200 3000
        python3 -c "import json; s=json.load(open('{tmp_path}/gw-{PORT}.sample')); assert s['rss_kb']==3000, s; assert s['peak_rss_kb']==5000, s; assert s['ready'] is True, s; assert s['pid']==1111, s; print('SAMPLE_OK')"
    """)
    proc = _run_bash(driver, {})
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "SAMPLE_OK" in proc.stdout


def test_start_gw_writes_planned_death_report(tmp_path):
    """start_gw 杀旧监听后留一份 planned 死亡报告（原因即替换原因）。"""
    driver = textwrap.dedent(f"""
        set -u
        export JARVIS_DATA_ROOT="{tmp_path}"
        export JARVIS_HOME="{REPO_ROOT}"
        export PYTHONPATH="{REPO_ROOT}"
        export JARVIS_VENV="python3"
        export WATCHDOG_LOG="{tmp_path}/watchdog.log"
        source "{os.path.abspath(SCRIPT)}"
        # Pre-clean: a previous failed run may have left a dummy listening
        # on this port; kill it so the sandbox starts from a free port.
        PREV_PID=$(port_listener_pid {PORT})
        [ -n "$PREV_PID" ] && kill "$PREV_PID" 2>/dev/null; sleep 1
        daemon_spawn(){{
          local logfile=$1 pidfile=$2; shift 2
          local port="" a
          for a in "$@"; do case "$a" in PORT=*) port=${{a#PORT=}};; esac; done
          nohup python3 "{os.path.abspath(FIXTURE)}" "$port" >"{tmp_path}/dummy-$port.log" 2>&1 &
          echo $! > "$pidfile"
        }}
        nohup python3 "{os.path.abspath(FIXTURE)}" {PORT} >"{tmp_path}/dummy-old.log" 2>&1 &
        OLD_PID=$!
        sleep 2
        [ "$(port_listener_pid {PORT})" = "$OLD_PID" ] || {{ echo "old listener not found"; exit 1; }}
        echo "old log line 1" >> "{tmp_path}/gw-{PORT}.log"
        echo "old log line 2" >> "{tmp_path}/gw-{PORT}.log"
        OK=0
        for attempt in 1 2 3 4 5 6 7 8 9 10 11 12; do
          if start_gw {PORT} "{tmp_path}/data" "rss_limit: 99999KB > 1258291KB"; then OK=1; break; fi
          grep -q "REPLACE DEFERRED" "{tmp_path}/watchdog.log" || {{ echo "start_gw failed (not deferred)"; exit 1; }}
          sleep 10
        done
        [ "$OK" = "1" ] || {{ echo "start_gw never succeeded"; exit 1; }}
        NEW_PID=$(cat "{tmp_path}/gw-{PORT}.pid")
        kill "$NEW_PID" 2>/dev/null; sleep 1
        REPORT="{tmp_path}/death-reports/gw-{PORT}-latest.json"
        [ -f "$REPORT" ] || {{ echo "no death report at $REPORT"; ls "{tmp_path}/death-reports" 2>&1; exit 1; }}
        [ -f "${{REPORT%.json}}.md" ] || {{ echo "no .md summary"; exit 1; }}
        python3 -c "
import json, sys
r = json.load(open('$REPORT'))
assert r['schema_version'] == 1, r
assert r['kind'] == 'gateway', r
assert r['pid'] == $OLD_PID, r
assert r['planned'] is True, r
assert r['death']['kind'] == 'planned_restart', r
assert r['death']['signal_name'] == 'SIGTERM', r
assert 'rss_limit' in (r['death']['reason'] or ''), r
assert r['diagnosis']['located'] is True, r
assert r['diagnosis']['confidence'] == 'certain', r
assert r['log_tail'] == ['old log line 1', 'old log line 2'], r
assert r['writer'] == 'run_watchdog', r
print('REPORT_OK')
"
        echo SANDBOX_OK
    """)
    proc = _run_bash(driver, {})
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "REPORT_OK" in proc.stdout
    assert "SANDBOX_OK" in proc.stdout


def test_main_rss_proactive_replacement_writes_death_report(tmp_path):
    """main() 的 RSS 主动替换（OOM 式冲高后的看门狗杀）留 planned 死亡报告，
    且每班采样文件在位（含峰值）。RSS_LIMIT_KB=1 让 dummy 的 RSS 必然超限。"""
    driver = textwrap.dedent(f"""
        set -u
        export JARVIS_DATA_ROOT="{tmp_path}"
        export JARVIS_HOME="{REPO_ROOT}"
        export PYTHONPATH="{REPO_ROOT}"
        export JARVIS_VENV="python3"
        export JARVIS_GATEWAY_PORTS="{PORT2}"
        export RSS_LIMIT_KB="1"
        export WATCHDOG_LOG="{tmp_path}/watchdog.log"
        source "{os.path.abspath(SCRIPT)}"
        # Pre-clean: a previous failed run may have left a dummy listening
        # on this port; kill it so the sandbox starts from a free port.
        PREV_PID=$(port_listener_pid {PORT2})
        [ -n "$PREV_PID" ] && kill "$PREV_PID" 2>/dev/null; sleep 1
        daemon_spawn(){{
          local logfile=$1 pidfile=$2; shift 2
          local port="" a
          for a in "$@"; do case "$a" in PORT=*) port=${{a#PORT=}};; esac; done
          nohup python3 "{os.path.abspath(FIXTURE)}" "$port" >"{tmp_path}/dummy-$port.log" 2>&1 &
          echo $! > "$pidfile"
        }}
        nohup python3 "{os.path.abspath(FIXTURE)}" {PORT2} >"{tmp_path}/dummy-old.log" 2>&1 &
        OLD_PID=$!
        sleep 2
        [ "$(port_listener_pid {PORT2})" = "$OLD_PID" ] || {{ echo "old listener not found"; exit 1; }}
        for attempt in 1 2 3 4 5 6 7 8 9 10 11 12; do
          main
          grep -q "REPLACED ok" "{tmp_path}/watchdog.log" && break
          grep -q "REPLACE DEFERRED" "{tmp_path}/watchdog.log" || {{ echo "main did not replace and not deferred"; exit 1; }}
          sleep 10
        done
        grep -q "REPLACED ok" "{tmp_path}/watchdog.log" || {{ echo "no replacement after retries"; exit 1; }}
        NEW_PID=$(cat "{tmp_path}/gw-{PORT2}.pid")
        kill "$NEW_PID" 2>/dev/null; sleep 1
        grep -q "REPLACED ok: old=$OLD_PID new=$NEW_PID" "{tmp_path}/watchdog.log" || {{ echo "no REPLACED ok line"; cat "{tmp_path}/watchdog.log"; exit 1; }}
        REPORT="{tmp_path}/death-reports/gw-{PORT2}-latest.json"
        [ -f "$REPORT" ] || {{ echo "no death report"; ls "{tmp_path}/death-reports" 2>&1; exit 1; }}
        python3 -c "
import json
r = json.load(open('$REPORT'))
assert r['pid'] == $OLD_PID, r
assert r['planned'] is True, r
assert r['death']['kind'] == 'planned_restart', r
assert 'rss_limit' in (r['death']['reason'] or ''), r
assert r['diagnosis']['located'] is True, r
s = json.load(open('{tmp_path}/gw-{PORT2}.sample'))
assert s['ready'] is True, s
assert s['rss_kb'] and s['rss_kb'] > 0, s
assert s['peak_rss_kb'] and s['peak_rss_kb'] >= s['rss_kb'], s
print('MAIN_REPORT_OK')
"
        echo SANDBOX_OK
    """)
    proc = _run_bash(driver, {}, timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "MAIN_REPORT_OK" in proc.stdout
    assert "SANDBOX_OK" in proc.stdout


def test_main_dead_gateway_writes_unplanned_death_report(tmp_path):
    """main() 发现死网关（无监听 + 无进程）时先写一份非 planned 死亡报告，
    再替换；pid 取自 pidfile，心跳与 RSS 峰值取自采样文件。"""
    sample = {
        "port": PORT2,
        "pid": 424242,
        "at": "2026-12-08T15:00:09Z",
        "probe": "200",
        "ready": True,
        "rss_kb": 1200000,
        "peak_rss_kb": 1250000,
    }
    (tmp_path / f"gw-{PORT2}.sample").write_text(json.dumps(sample), encoding="utf-8")
    (tmp_path / f"gw-{PORT2}.pid").write_text("424242\n", encoding="utf-8")
    (tmp_path / f"gw-{PORT2}.log").write_text("gateway log line\n", encoding="utf-8")
    driver = textwrap.dedent(f"""
        set -u
        export JARVIS_DATA_ROOT="{tmp_path}"
        export JARVIS_HOME="{REPO_ROOT}"
        export PYTHONPATH="{REPO_ROOT}"
        export JARVIS_VENV="python3"
        export JARVIS_GATEWAY_PORTS="{PORT2}"
        export WATCHDOG_LOG="{tmp_path}/watchdog.log"
        source "{os.path.abspath(SCRIPT)}"
        # Pre-clean: a previous failed run may have left a dummy listening
        # on this port; kill it so the sandbox starts from a free port.
        PREV_PID=$(port_listener_pid {PORT2})
        [ -n "$PREV_PID" ] && kill "$PREV_PID" 2>/dev/null; sleep 1
        daemon_spawn(){{
          local logfile=$1 pidfile=$2; shift 2
          local port="" a
          for a in "$@"; do case "$a" in PORT=*) port=${{a#PORT=}};; esac; done
          nohup python3 "{os.path.abspath(FIXTURE)}" "$port" >"{tmp_path}/dummy-$port.log" 2>&1 &
          echo $! > "$pidfile"
        }}
        main
        NEW_PID=$(cat "{tmp_path}/gw-{PORT2}.pid")
        kill "$NEW_PID" 2>/dev/null; sleep 1
        REPORT="{tmp_path}/death-reports/gw-{PORT2}-latest.json"
        [ -f "$REPORT" ] || {{ echo "no death report"; ls "{tmp_path}/death-reports" 2>&1; exit 1; }}
        python3 -c "
import json
r = json.load(open('$REPORT'))
assert r['pid'] == 424242, r
assert r['planned'] is False, r
assert r['death']['kind'] == 'vanished', r
assert r['rss']['peak_kb'] == 1250000, r
assert r['rss']['last_kb'] == 1200000, r
assert r['last_heartbeat']['at'] == '2026-12-08T15:00:09Z', r
assert r['diagnosis']['located'] is True, r
assert 'OOM' in r['diagnosis']['cause'], r
print('DEAD_REPORT_OK')
"
        echo SANDBOX_OK
    """)
    proc = _run_bash(driver, {}, timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "DEAD_REPORT_OK" in proc.stdout
    assert "SANDBOX_OK" in proc.stdout
