"""I/J v59: workflow advance threads are admission-bounded.

Probe before the fix: 20 slow background runs spawned 20 advance
threads, all admitted; every spawn site (start/recover/reconcile/
resume/approval-resume) created a bare thread with no global cap and
no per-run single-flight, so a hung node accumulated threads without
limit and a duplicate recovery queued a second thread to re-walk the
same run. Admission is now process-wide: cap
JARVIS_WORKFLOW_MAX_IN_FLIGHT (default 32, clamp [1,1024], garbage
fallback), same run single-flight, full fails fast workflow_busy
before creating a run, slot released only when the advance thread
truly ends.
"""
import threading
import time

import pytest

from src.workflow.definition import normalise_definition
from src.workflow.engine import WorkflowRuntime, _workflow_max_in_flight
from src.workflow.store import StoreError, WorkflowStore


class _Bridge:
    def __init__(self, release):
        self.release = release
        self.entered = 0
        self.lock = threading.Lock()

    def submit_task(self, **kwargs):
        return {"goal_id": "g1", "state": "running"}

    def run_agent(self, **kwargs):
        with self.lock:
            self.entered += 1
        self.release.wait(30)
        return {"goal_id": "g1", "state": "completed", "summary": "ok"}

    def notify(self, **kwargs):
        return {"notified": True}


def _definition():
    return {
        "schema_version": 1, "name": "slow", "description": "",
        "enabled": True, "variables": {}, "triggers": [{"type": "manual"}],
        "nodes": [
            {"id": "start", "type": "start", "name": "s", "config": {}},
            {"id": "a1", "type": "agent", "name": "a",
             "config": {"instruction": "slow", "timeout_seconds": 60}},
            {"id": "end", "type": "end", "name": "e", "config": {}},
        ],
        "edges": [{"from": "start", "to": "a1"},
                  {"from": "a1", "to": "end"}],
    }


def _runtime(tmp_path, release):
    store = WorkflowStore(str(tmp_path / "wf.db"))
    bridge = _Bridge(release)
    runtime = WorkflowRuntime(store=store, bridge=bridge)
    record = store.create_definition(
        normalise_definition(_definition(), owner_account_id="root",
                             created_by="root"),
        owner_account_id="root", created_by="root")
    return store, bridge, runtime, record


def _wait_until(predicate, timeout=10.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return predicate()


def test_cap_full_fails_fast_without_creating_run(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKFLOW_MAX_IN_FLIGHT", "2")
    release = threading.Event()
    store, bridge, runtime, record = _runtime(tmp_path, release)
    try:
        runtime.start_run(record, submitted_by="root", background=True)
        runtime.start_run(record, submitted_by="root", background=True)
        assert _wait_until(lambda: bridge.entered == 2)
        with pytest.raises(StoreError) as excinfo:
            runtime.start_run(record, submitted_by="root", background=True)
        assert excinfo.value.code == "workflow_busy"
        assert excinfo.value.status_code == 503
        # Busy refusal created no orphan run.
        assert len(store.list_runs(limit=50)) == 2
    finally:
        release.set()
    assert _wait_until(
        lambda: all(r["status"] == "completed"
                    for r in store.list_runs(limit=50)))


def test_same_run_single_flight_no_second_thread(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKFLOW_MAX_IN_FLIGHT", "8")
    release = threading.Event()
    store, bridge, runtime, record = _runtime(tmp_path, release)
    try:
        run = runtime.start_run(record, submitted_by="root",
                                background=True)
        assert _wait_until(lambda: bridge.entered == 1)
        # Duplicate advance for the in-flight run spawns nothing.
        assert runtime._spawn_advance(
            run["run_id"], "a1", "workflow-dup") is False
        time.sleep(0.2)
        assert bridge.entered == 1
    finally:
        release.set()
    assert _wait_until(
        lambda: store.get_run(run["run_id"])["status"] == "completed")
    # Slot truly released: the same run may advance again (terminal
    # run returns immediately, no node re-execution).
    assert _wait_until(lambda: runtime._spawn_advance(
        run["run_id"], "a1", "workflow-again"))
    assert _wait_until(lambda: bridge.entered == 1)


def test_env_clamp_and_garbage_fallback(monkeypatch):
    monkeypatch.setenv("JARVIS_WORKFLOW_MAX_IN_FLIGHT", "0")
    assert _workflow_max_in_flight() == 1
    monkeypatch.setenv("JARVIS_WORKFLOW_MAX_IN_FLIGHT", "99999")
    assert _workflow_max_in_flight() == 1024
    monkeypatch.setenv("JARVIS_WORKFLOW_MAX_IN_FLIGHT", "garbage")
    assert _workflow_max_in_flight() == 32
    monkeypatch.delenv("JARVIS_WORKFLOW_MAX_IN_FLIGHT")
    assert _workflow_max_in_flight() == 32


def test_no_bare_advance_thread_spawn_sites():
    import pathlib
    source = pathlib.Path("src/workflow/engine.py").read_text(
        encoding="utf-8")
    assert "target=self._advance_thread" not in source
    assert source.count("_spawn_advance(") >= 4
