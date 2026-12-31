"""Timeout sweep batch 2: registered residuals from batch 1.

- Employee wave (execute_tasks) must be time-bounded; a hung provider
  must not hang the caller forever or leave the task RUNNING.
- Agents ending COMPLETED/FAILED are reusable: run_workflow with more
  tasks than agents must progress wave by wave, not busy-loop.
- AgentPool.execute_parallel accepts a timeout.
- ExportPool.run accepts a timeout.
- Workflow parallel node config timeout_seconds bounds branch wait.
"""
import threading
import time

import pytest

import src.ai.employee as employee_mod
from src.ai.employee import AgentPool, Employee, EmployeeTaskStatus


class _FastProvider:
    def generate_with_retry(self, prompt, **kwargs):
        return "ok"


class _HangProvider:
    def __init__(self):
        self.release = threading.Event()

    def generate_with_retry(self, prompt, **kwargs):
        self.release.wait(30)
        return "late"


@pytest.fixture(autouse=True)
def _no_correction_rules(monkeypatch):
    monkeypatch.setattr(employee_mod, "_correction_rules_block", lambda agent: "")


def _employee(provider, agents=1):
    return Employee(
        name="sweep2", provider=provider, agent_count=agents,
        enable_observability=False,
    )


def test_execute_tasks_wave_timeout_marks_failed_and_returns():
    provider = _HangProvider()
    emp = _employee(provider)
    task_id = emp.add_task("hang", "general")
    emp.distribute_tasks([task_id])
    start = time.monotonic()
    try:
        results = emp.execute_tasks([task_id], timeout_seconds=0.3)
    finally:
        provider.release.set()
    assert time.monotonic() - start < 10
    assert results[task_id]["status"] == "failed"
    assert "timeout" in results[task_id]["error"].lower() or "超时" in results[task_id]["error"]
    assert emp.tasks[task_id].status == EmployeeTaskStatus.FAILED


def test_run_workflow_more_tasks_than_agents_progresses():
    emp = _employee(_FastProvider(), agents=1)
    out = {}
    thread = threading.Thread(
        target=lambda: out.update(emp.run_workflow(
            [{"description": "a"}, {"description": "b"}, {"description": "c"}]
        )),
        daemon=True,
    )
    thread.start()
    thread.join(15)
    assert not thread.is_alive(), "run_workflow busy-looped on second wave"
    assert out["completed"] == 3


def test_execute_parallel_timeout_returns_error_entry():
    provider = _HangProvider()
    pool = AgentPool("sweep2-pool")
    pool.add_employee(_employee(provider))
    start = time.monotonic()
    try:
        results = pool.execute_parallel(
            [{"description": "hang"}], timeout_seconds=0.3)
    finally:
        provider.release.set()
    assert time.monotonic() - start < 10
    assert "error" in results["sweep2"]


def test_export_pool_run_timeout():
    from src.gateway.export_pool import ExportPool

    pool = ExportPool(max_workers=1, max_tasks_per_thread=100)
    release = threading.Event()
    try:
        with pytest.raises(TimeoutError):
            pool.run(lambda: release.wait(30), timeout=0.3)
    finally:
        release.set()
        pool.shutdown(wait=False)


def test_workflow_parallel_branch_timeout(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKFLOW_PARALLEL_TIMEOUT_SECONDS", "0.3")
    from src.workflow.engine import WorkflowRuntime
    from src.workflow.store import WorkflowStore

    release = threading.Event()

    class SlowBridge:
        def submit_task(self, **kwargs):
            return {"goal_id": "g1", "state": "running"}

        def run_agent(self, **kwargs):
            release.wait(30)
            return {"goal_id": "g1", "state": "completed", "summary": "late"}

        def notify(self, **kwargs):
            return {"notified": True}

    from src.workflow.definition import normalise_definition

    store = WorkflowStore(str(tmp_path / "wf.db"))
    runtime = WorkflowRuntime(store=store, bridge=SlowBridge())
    definition = {
        "schema_version": 1,
        "name": "parallel-timeout",
        "description": "",
        "enabled": True,
        "variables": {},
        "triggers": [{"type": "manual"}],
        "nodes": [
            {"id": "start", "type": "start", "name": "s", "config": {}},
            {"id": "par", "type": "parallel", "name": "p",
             "config": {"timeout_seconds": 0.3}},
            {"id": "a1", "type": "agent", "name": "a1",
             "config": {"instruction": "x", "timeout_seconds": 60}},
            {"id": "a2", "type": "agent", "name": "a2",
             "config": {"instruction": "y", "timeout_seconds": 60}},
            {"id": "join", "type": "join", "name": "j", "config": {"mode": "all"}},
            {"id": "end", "type": "end", "name": "e", "config": {}},
        ],
        "edges": [
            {"from": "start", "to": "par"},
            {"from": "par", "to": "a1"},
            {"from": "par", "to": "a2"},
            {"from": "a1", "to": "join"},
            {"from": "a2", "to": "join"},
            {"from": "join", "to": "end"},
        ],
    }
    start = time.monotonic()
    try:
        record = store.create_definition(
            normalise_definition(definition, owner_account_id="root", created_by="root"),
            owner_account_id="root", created_by="root",
        )
        run = runtime.start_run(
            record, submitted_by="root", owner_account_id="root",
            background=False,
        )
    finally:
        release.set()
    assert time.monotonic() - start < 15
    assert run["status"] == "failed"
    assert "timeout" in str(run.get("error") or "").lower() or "超时" in str(run.get("error") or "")
