"""Tests for scripts/run_watchdog.sh (charter decision 2, item 4).

The kill-before-start behaviour is verified against the real script
functions in a sandbox: a dummy HTTP server stands in for a gateway,
daemon_spawn is stubbed to spawn the same dummy, and start_gw must kill
the old listener before the new one takes over (the 2026-11-24 defect
was: spawn-only, single-instance guard rejects the new process, pidfile
points at a dead pid, log still claims "(re)started").
"""
import os
import subprocess
import textwrap

import pytest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "scripts", "run_watchdog.sh")
FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "dummy_ready_server.py")
PORT = 18993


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
        start_gw {PORT} "{tmp_path}/data" || {{ echo "start_gw rc=$?"; exit 1; }}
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
