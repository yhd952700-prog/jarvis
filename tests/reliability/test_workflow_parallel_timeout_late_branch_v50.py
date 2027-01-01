"""I/J v50: parallel-timeout late branch must not run further nodes.

Probe before the fix: branch timeout failed the run, the main walk's
finally discarded the cancellation mark while the slow branch thread
was still inside its agent node; on release the branch no longer saw
the mark and executed its next node ('after') after the run was
already terminal-failed. The mark must live until every branch
thread truly finishes, then be discarded (no leak).
"""
import threading
import time

from src.workflow.definition import normalise_definition
from src.workflow.engine import WorkflowRuntime
from src.workflow.store import WorkflowStore


class _Bridge:
    def __init__(self, release):
        self.release = release
        self.calls = []
        self.lock = threading.Lock()

    def submit_task(self, **kwargs):
        return {"goal_id": "g1", "state": "running"}

    def run_agent(self, **kwargs):
        instruction = kwargs.get("instruction")
        with self.lock:
            self.calls.append(instruction)
        if instruction == "slow":
            self.release.wait(30)
        return {"goal_id": "g1", "state": "completed", "summary": "ok"}

    def notify(self, **kwargs):
        return {"notified": True}


def _definition(timeout=0.3):
    return {
        "schema_version": 1, "name": "parallel-late", "description": "",
        "enabled": True, "variables": {}, "triggers": [{"type": "manual"}],
        "nodes": [
            {"id": "start", "type": "start", "name": "s", "config": {}},
            {"id": "par", "type": "parallel", "name": "p",
             "config": {"timeout_seconds": timeout}},
            {"id": "a1", "type": "agent", "name": "a1",
             "config": {"instruction": "slow", "timeout_seconds": 60}},
            {"id": "a3", "type": "agent", "name": "a3",
             "config": {"instruction": "after", "timeout_seconds": 60}},
            {"id": "a2", "type": "agent", "name": "a2",
             "config": {"instruction": "fast", "timeout_seconds": 60}},
            {"id": "join", "type": "join", "name": "j", "config": {"mode": "all"}},
            {"id": "end", "type": "end", "name": "e", "config": {}},
        ],
        "edges": [
            {"from": "start", "to": "par"}, {"from": "par", "to": "a1"},
            {"from": "par", "to": "a2"}, {"from": "a1", "to": "a3"},
            {"from": "a3", "to": "join"}, {"from": "a2", "to": "join"},
            {"from": "join", "to": "end"},
        ],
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


def _wait_until(predicate, timeout=5.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return predicate()


def test_late_branch_does_not_run_next_node_after_timeout(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKFLOW_PARALLEL_TIMEOUT_SECONDS", "0.3")
    release = threading.Event()
    store, bridge, runtime, record = _runtime(tmp_path, release)
    try:
        run = runtime.start_run(record, submitted_by="root",
                                owner_account_id="root", background=False)
        assert run["status"] == "failed"
        assert "slow" in bridge.calls
        assert "fast" in bridge.calls
        # Mark retained while the slow branch thread is still in flight.
        assert run["run_id"] in runtime._cancelled
    finally:
        release.set()
    # Branch thread finishes its current node, then must stop: the
    # next node never executes and the mark is cleaned up, not leaked.
    assert _wait_until(lambda: run["run_id"] not in runtime._cancelled)
    assert "after" not in bridge.calls
    assert store.get_run(run["run_id"])["status"] == "failed"


def test_normal_parallel_completion_unaffected(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKFLOW_PARALLEL_TIMEOUT_SECONDS", "30")
    release = threading.Event()
    release.set()
    store, bridge, runtime, record = _runtime(tmp_path, release)
    run = runtime.start_run(record, submitted_by="root",
                            owner_account_id="root", background=False)
    assert run["status"] == "completed"
    assert sorted(bridge.calls) == ["after", "fast", "slow"]
    assert runtime._cancelled == set()
    assert runtime._branch_futures == {}


def test_second_run_on_same_runtime_unaffected(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKFLOW_PARALLEL_TIMEOUT_SECONDS", "0.3")
    release = threading.Event()
    store, bridge, runtime, record = _runtime(tmp_path, release)
    try:
        first = runtime.start_run(record, submitted_by="root",
                                  owner_account_id="root", background=False)
        assert first["status"] == "failed"
    finally:
        release.set()
    assert _wait_until(lambda: not runtime._cancelled)
    monkeypatch.setenv("JARVIS_WORKFLOW_PARALLEL_TIMEOUT_SECONDS", "30")
    second = runtime.start_run(record, submitted_by="root",
                               owner_account_id="root", background=False)
    assert second["status"] == "completed"
