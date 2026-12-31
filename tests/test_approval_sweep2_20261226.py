"""Approval binding sweep batch 2 (2026-12-26).

Gaps: workflow reconcile advanced on an OLD approved slip for a node
even when the node's current wait is a newer pending approval
(list_approvals is created_at DESC, so approved[-1] was the oldest);
a2b verify crashed on malformed created/expires instead of
fail-closed not_approved.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.workflow.definition import normalise_definition  # noqa: E402
from src.workflow.engine import ExecutionBridge, WorkflowRuntime  # noqa: E402
from src.workflow.store import WorkflowStore  # noqa: E402


class _Bridge(ExecutionBridge):
    def __init__(self):
        self.submitted = []

    def submit_task(self, *, instruction, scope, project_id,
                    owner_account_id, employee_name):
        self.submitted.append(instruction)
        return {"goal_id": "g1", "state": "running"}

    def run_agent(self, *, instruction, scope, project_id,
                  owner_account_id, employee_name, timeout_seconds,
                  should_stop=None):
        self.submitted.append(instruction)
        return {"goal_id": "g1", "state": "completed", "summary": "ok",
                "artifacts": [], "task_count": 1}

    def notify(self, *, message, level, run_id, definition_name, node_name):
        return {"delivered": ["event"], "message": message}


def _flow():
    return {
        "schema_version": 1, "name": "sweep2", "description": "",
        "enabled": True, "variables": {},
        "nodes": [
            {"id": "start", "type": "start", "name": "开始", "config": {}},
            {"id": "ap", "type": "approval", "name": "人工审批",
             "config": {"operation": "确认执行", "approvers": ["root"]}},
            {"id": "after", "type": "task", "name": "after",
             "config": {"instruction": "审批后任务"}},
            {"id": "end", "type": "end", "name": "结束", "config": {}},
        ],
        "edges": [{"from": "start", "to": "ap"},
                  {"from": "ap", "to": "after"},
                  {"from": "after", "to": "end"}],
        "triggers": [{"type": "manual"}],
    }


def _waiting_run(tmp_path):
    store = WorkflowStore(str(tmp_path / "workflow.db"))
    bridge = _Bridge()
    runtime = WorkflowRuntime(store, bridge)
    normalised = normalise_definition(
        _flow(), owner_account_id="root", created_by="root")
    record = store.create_definition(
        normalised, owner_account_id="root", created_by="root")
    run = runtime.start_run(record, submitted_by="root",
                            owner_account_id="root", background=False)
    assert run["status"] == "waiting_approval", run
    return store, bridge, runtime, run


def test_reconcile_does_not_advance_on_old_approved_when_new_pending(tmp_path):
    store, bridge, runtime, run = _waiting_run(tmp_path)
    first = store.list_approvals(run_id=run["run_id"])[0]
    # First visit approved (crash-window state), then node revisited:
    # a NEW pending approval is the current wait.
    store.decide_approval(first["approval_id"], decision="approved",
                          decided_by="root")
    step = store.get_step_by_node(run["run_id"], "ap")
    second = store.create_approval(
        run_id=run["run_id"], step_id=step["step_id"], node_id="ap",
        def_id=str(run.get("def_id") or ""), title="人工审批",
        operation="确认执行", reason="再次确认", approvers=["root"],
        submitted_by="root", owner_account_id="root", timeout_seconds=0)
    store.set_run_waiting_approval(run["run_id"], "ap")
    fresh = store.get_run(run["run_id"])
    assert runtime._reconcile_approved_segment(fresh) is False
    after = store.get_run(run["run_id"])
    assert after["status"] == "waiting_approval"
    assert after["current_node_id"] == "ap"
    assert store.get_approval(second["approval_id"])["status"] == "pending"
    assert bridge.submitted == []


def test_reconcile_advances_when_latest_approval_approved(tmp_path):
    store, bridge, runtime, run = _waiting_run(tmp_path)
    first = store.list_approvals(run_id=run["run_id"])[0]
    store.decide_approval(first["approval_id"], decision="approved",
                          decided_by="root")
    fresh = store.get_run(run["run_id"])
    assert runtime._reconcile_approved_segment(fresh) is True


def test_a2b_verify_malformed_expiry_fail_closed(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_A2B_STATE_FILE", str(tmp_path / "a2b.json"))
    import src.gateway.a2b as a2b
    import src.workflow.store as store_mod

    class _Store:
        def get_approval(self, approval_id):
            return {"approval_id": approval_id, "operation": "op",
                    "status": "approved", "submitted_by": "root",
                    "approvers": ["root"], "created_at": "not-a-time",
                    "expires_at": "also-bad", "run_id": ""}

        def get_run(self, run_id):
            return None

    monkeypatch.setattr(store_mod, "get_workflow_store", lambda: _Store())
    record = a2b.verify_approval_before_action("apr_x", "op", actor="root")
    assert record["verdict"] == "not_approved"
