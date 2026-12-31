"""watchdog-check guards: residual watchdog surfaces.

watch-check (MemoryWatchdog/DiskPressure) and heartbeat-b
(LoopStallWatchdog) judged surfaces are not redone. Residual:
dispatch watchdog_scan tampered rows, parent_watch garbage pid,
gateway metrics watchdog beat/threshold, dispatch watchdog poll
audit error echo.
"""
from __future__ import annotations

import subprocess
import sys

import pytest


def _store(tmp_path):
    from src.integrations.paperclip.task_dispatch import (
        TaskDispatchStore)
    return TaskDispatchStore(str(tmp_path / "dispatch.db"))


_seq = [0]


def _insert(store, claim_id, lease, agent="agent", wake=None):
    _seq[0] += 1
    conn = store._connection()
    conn.execute(
        "INSERT INTO execution_claims(claim_id,space_id,task_id,"
        "wake_id,run_id,agent_id,attempt,claimed_at,heartbeat_at,"
        "lease_expires_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
        (claim_id, "sp", f"task-{_seq[0]}", wake,
         f"run-{_seq[0]}", agent, 1,
         100.0, 100.0, lease))
    conn.commit()


def test_watchdog_scan_tampered_lease_reclaimed_no_repr(tmp_path):
    store = _store(tmp_path)
    _insert(store, "{'api_key':'SECRET1'}", 200.0,
            agent="{'x':'SECRET2'}")
    _insert(store, "claim-text", "abc")
    _insert(store, "claim-inf", float("inf"))
    _insert(store, "claim-huge", 1e308)
    _insert(store, "claim-live", 9999999999.0)  # year 2286: tampered
    result = store.watchdog_scan(now=100000.0)
    blob = repr(result)
    assert "SECRET1" not in blob and "SECRET2" not in blob
    assert result["expired_count"] == 5
    again = store.watchdog_scan(now=100000.0)
    assert again["expired_count"] == 0


def test_watchdog_scan_fresh_claim_untouched(tmp_path):
    store = _store(tmp_path)
    _insert(store, "claim-fresh", 100100.0)
    result = store.watchdog_scan(now=100000.0)
    assert result["expired_count"] == 0


@pytest.mark.parametrize("pid", [True, -5, 0, "123", {"k": "S"},
                                 10 ** 30, 1.5, float("nan")])
def test_parent_watch_garbage_pid_no_thread(pid):
    from src.common.parent_watch import watch_parent
    assert watch_parent(None, parent_pid=pid, interval=0.05) is None


def test_parent_watch_garbage_on_exit_still_stops_server():
    from src.common.parent_watch import watch_parent
    parent = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(0.2)"])

    class Srv:
        should_exit = False
    srv = Srv()
    thread = watch_parent(srv, parent_pid=parent.pid, interval=0.05,
                          on_exit="not-callable")
    assert thread is not None
    thread.join(timeout=5)
    parent.wait(timeout=5)
    assert srv.should_exit is True


def test_metrics_watchdog_garbage_beat_threshold():
    from src.gateway.health import _metrics_payload_sync

    class FakeWatchdog:
        threshold = {"k": "SECRET3"}

        def last_heartbeat(self):
            return {"last_heartbeat_at": {"k": "SECRET4"},
                    "last_heartbeat_age_seconds": float("inf"),
                    "status": {"k": "SECRET5"}}
    payload = _metrics_payload_sync("trace", FakeWatchdog())
    wd = payload["watchdog"]
    assert "SECRET" not in repr(wd)
    assert wd["status"] in ("ok", "stalled", "unknown")
    assert wd["loop_stall_threshold_seconds"] == 15.0
    assert wd["loop_last_heartbeat_age_seconds"] is None

    class NonDictWatchdog:
        threshold = float("inf")

        def last_heartbeat(self):
            return "garbage"
    payload = _metrics_payload_sync("trace", NonDictWatchdog())
    assert payload["watchdog"]["status"] == "unknown"
    assert payload["watchdog"]["loop_stall_threshold_seconds"] == 15.0


def test_dispatch_watchdog_poll_audit_no_error_echo():
    import inspect

    from src.tasks import local_handlers
    src = inspect.getsource(local_handlers.dispatch_watchdog_poll)
    assert "{exc}" not in src
    assert "type(exc).__name__" in src
