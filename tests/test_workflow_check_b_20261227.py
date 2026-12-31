"""Workflow check b 2026-12-27: runtime entry/execution judgement.

登记: docs/WORKFLOW-CHECK-20261226.md 续批 b 节
"""
from __future__ import annotations

import pytest


def _runtime(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    from src.workflow.engine import ExecutionBridge, WorkflowRuntime
    from src.workflow.store import WorkflowStore

    class Bridge(ExecutionBridge):
        def __init__(self):
            self.agent_calls = []

        def submit_task(self, **kw):
            return {"goal_id": "g", "state": "completed"}

        def run_agent(self, **kw):
            self.agent_calls.append(kw)
            return {"goal_id": "g", "state": "completed"}

        def notify(self, **kw):
            return ["not-a-dict"]

    store = WorkflowStore(str(tmp_path / "w.db"))
    bridge = Bridge()
    return store, bridge, WorkflowRuntime(store, bridge, sleep=lambda _: None)


def _record(nodes=None, edges=None, **over):
    nodes = nodes or [{"id": "s", "type": "start"}, {"id": "e", "type": "end"}]
    edges = edges or [{"from": "s", "to": "e"}]
    record = {
        "def_id": "wf_x", "version": 1, "enabled": True,
        "owner_account_id": "root",
        "definition": {"name": "t", "nodes": nodes, "edges": edges,
                       "triggers": [{"type": "manual"}]},
    }
    record.update(over)
    return record


def test_start_run_judges_record_and_flags(tmp_path, monkeypatch):
    from src.workflow.store import StoreError

    store, _bridge, runtime = _runtime(tmp_path, monkeypatch)
    # enabled="false" / container must never run a disabled workflow.
    for enabled in ("false", "0", {"x": 1}, None):
        with pytest.raises(StoreError):
            runtime.start_run(_record(enabled=enabled), background=False)
    for bad in ([], "x", {"enabled": True},
                _record(def_id={"secret": "x"}),
                _record(version="abc"), _record(version=10 ** 30),
                _record(definition=[])):
        with pytest.raises(StoreError) as caught:
            runtime.start_run(bad, background=False)
        assert "secret" not in str(caught.value)
    with pytest.raises(StoreError):
        runtime.start_run(_record(), background="false")
    with pytest.raises(StoreError) as caught:
        runtime.start_run(_record(), background=False,
                          space_id={"secret": "x"})
    assert "secret" not in str(caught.value)
    assert store.list_runs(limit=10) == []
    run = runtime.start_run(_record(), background=False, space_id="space-1")
    assert run["status"] == "completed" and run["space_id"] == "space-1"


def test_runtime_init_judges_shapes(tmp_path, monkeypatch):
    from src.workflow.engine import WorkflowRuntime

    store, bridge, _runtime_obj = _runtime(tmp_path, monkeypatch)
    for bad_steps in ("abc", float("nan"), float("inf"), -5, 0, True, 10 ** 30):
        with pytest.raises((TypeError, ValueError)):
            WorkflowRuntime(store, bridge, max_steps=bad_steps)
    with pytest.raises((TypeError, ValueError)):
        WorkflowRuntime(store="x", bridge=bridge)
    with pytest.raises((TypeError, ValueError)):
        WorkflowRuntime(store, bridge="x")
    with pytest.raises((TypeError, ValueError)):
        WorkflowRuntime(store, bridge, sleep="x")
    with pytest.raises((TypeError, ValueError)):
        WorkflowRuntime(store, bridge, durable_db_dir={"secret": "x"})
    ok = WorkflowRuntime(store, bridge, max_steps=10,
                         durable_db_dir=str(tmp_path / "dbos"))
    assert ok._max_steps == 10


def test_decision_cancel_expire_judge_identity(tmp_path, monkeypatch):
    from src.workflow.store import StoreError

    store, _bridge, runtime = _runtime(tmp_path, monkeypatch)
    nodes = [{"id": "s", "type": "start"},
             {"id": "ap", "type": "approval", "config": {"operation": "op"}},
             {"id": "e", "type": "end"}]
    edges = [{"from": "s", "to": "ap"}, {"from": "ap", "to": "e"}]
    run = runtime.start_run(_record(nodes, edges), background=False)
    assert run["status"] == "waiting_approval"
    approval = store.list_approvals(status="pending")[0]
    for kwargs in ({"approval_id": {"secret": "x"}},
                   {"decided_by": {"secret": "x"}},
                   {"comment": {"secret": "x"}}):
        call = {"approval_id": approval["approval_id"],
                "decision": "approved", "decided_by": "root"}
        call.update(kwargs)
        with pytest.raises(StoreError) as caught:
            runtime.apply_approval_decision(**call)
        assert "secret" not in str(caught.value)
    assert store.get_approval(approval["approval_id"])["status"] == "pending"
    with pytest.raises(StoreError) as caught:
        runtime.cancel_run(run["run_id"], cancelled_by={"secret": "x"})
    assert "secret" not in str(caught.value)
    assert store.get_run(run["run_id"])["status"] == "waiting_approval"
    for bad_now in ("abc", float("nan"), float("inf"), -1, {"x": 1}):
        with pytest.raises(StoreError):
            runtime.expire_overdue(now=bad_now)
    with pytest.raises((StoreError, ValueError)) as caught:
        runtime.recovery_status(run["run_id"], space_id={"secret": "x"})
    assert "secret" not in str(caught.value)
    with pytest.raises(StoreError) as caught:
        runtime.resume_run({"secret": "x"})
    assert "secret" not in str(caught.value)


def test_node_config_and_bridge_result_judged(tmp_path, monkeypatch):
    store, bridge, runtime = _runtime(tmp_path, monkeypatch)
    agent = [{"id": "s", "type": "start"},
             {"id": "a", "type": "agent",
              "config": {"instruction": {"secret": "x"}}},
             {"id": "e", "type": "end"}]
    edges = [{"from": "s", "to": "a"}, {"from": "a", "to": "e"}]
    # check-f/g/h: a secret-shaped key in node config is refused
    # at the payload judge before any run exists (stricter than
    # the old failed-run path); agent never called, no echo.
    from src.workflow.store import StoreError
    with pytest.raises(StoreError) as caught:
        runtime.start_run(_record(agent, edges), background=False)
    assert bridge.agent_calls == []
    assert "secret" not in str(caught.value)
    agent[1]["config"] = {"instruction": "hi", "timeout_seconds": 10 ** 12}
    run = runtime.start_run(_record(agent, edges), background=False)
    assert run["status"] == "completed"
    assert bridge.agent_calls[-1]["timeout_seconds"] <= 86400
    agent[1]["config"] = {"instruction": "hi", "timeout_seconds": "abc"}
    run = runtime.start_run(_record(agent, edges), background=False)
    assert run["status"] == "completed"
    assert bridge.agent_calls[-1]["timeout_seconds"] == 600
    agent[1]["config"] = []
    run = runtime.start_run(_record(agent, edges), background=False)
    assert run["status"] == "failed"
    notify = [{"id": "s", "type": "start"},
              {"id": "n", "type": "notify", "config": {"message": "hi"}},
              {"id": "e", "type": "end"}]
    run = runtime.start_run(
        _record(notify, [{"from": "s", "to": "n"}, {"from": "n", "to": "e"}]),
        background=False)
    assert run["status"] == "failed"
    assert "not-a-dict" not in str(run.get("error") or "")


def test_definition_helpers_tolerate_garbage():
    from src.workflow.definition import (
        evaluate_condition, node_by_id, outgoing_edges, start_node_id)

    assert node_by_id([], "s") is None
    assert node_by_id({"nodes": "abc"}, "s") is None
    assert node_by_id({"nodes": [123, {"id": "s"}]}, "s") == {"id": "s"}
    assert outgoing_edges([], "s") == []
    assert outgoing_edges({"edges": "abc"}, "s") == []
    with pytest.raises(Exception):
        start_node_id([])
    assert evaluate_condition(
        {"field": "a", "op": "contains", "value": {"x": 1}},
        {"a": "hello"}) is False
    assert evaluate_condition([], {}) is False
    assert evaluate_condition({"field": "a", "op": "eq", "value": 1}, []) is False


def test_workflow_value_runtime_authority():
    from src.common.workflow_value import (
        workflow_max_steps_or_none, workflow_now_or_none,
        workflow_timeout_or_none)

    assert workflow_max_steps_or_none(500) == 500
    for bad in ("500", float("nan"), 0, -1, True, 10 ** 9):
        assert workflow_max_steps_or_none(bad) is None
    assert workflow_now_or_none(1000) == 1000.0
    for bad in ("1000", float("nan"), float("inf"), -1, True, [1]):
        assert workflow_now_or_none(bad) is None
    assert workflow_timeout_or_none(None, default=600) == 600
    assert workflow_timeout_or_none("abc", default=600) == 600
    assert workflow_timeout_or_none(10 ** 12, default=600) == 86400
    assert workflow_timeout_or_none(-5, default=600) == 1
