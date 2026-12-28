"""Workflow check e: exact shapes, bridge results, run context."""
import pytest

from src.common.workflow_value import (
    owners_or_none, workflow_bool_or_none, workflow_condition_eq,
    workflow_condition_truthy, workflow_graph_out,
    workflow_http_error_parts, workflow_label_or_none,
    workflow_payload_or_none, workflow_store_like)
from src.workflow.engine import (
    GatewayExecutionBridge, NodeFailure, _RunContext,
    _approval_avatar_attribution, _audit_receipt, _next_node_id,
    _retry_policy)

SECRET = "sk-probe-secret-1234567890"


class EvilStr(str):
    def strip(self, *args):
        return SECRET


class EvilDict(dict):
    def get(self, key, default=None):
        return SECRET


class EvilList(list):
    def __len__(self):
        return 1

    def __iter__(self):
        return iter([SECRET] * 5000)


def test_exact_shapes_and_payload():
    assert workflow_bool_or_none(
        type("E", (int,), {"__eq__": lambda s, o: True})(7)) is None
    assert workflow_label_or_none(EvilStr("alice")) is None
    assert workflow_payload_or_none({"x": float("nan")}) is None
    assert workflow_payload_or_none({"x": float("inf")}) is None
    assert workflow_payload_or_none(EvilDict(a=1)) is None
    assert workflow_payload_or_none({"x": EvilStr("a")}) is None
    deep = 1
    for _ in range(500):
        deep = {"x": deep}
    assert workflow_payload_or_none(deep) is None
    assert workflow_payload_or_none({"x": "\ud800"}) is None
    assert workflow_payload_or_none({"ok": [1, "a", None]}) == {"ok": [1, "a", None]}


def test_owners_graph_condition_bounded():
    assert owners_or_none(EvilList(["alice"])) is None
    assert owners_or_none([f"u{i}" for i in range(20000)]) is None
    assert owners_or_none([SECRET]) is None
    graph = workflow_graph_out({
        "nodes": EvilList([{"id": "a", "type": "task"}]),
        "space_id": SECRET})
    assert graph["nodes"] == [] and graph["space_id"] == ""
    graph = workflow_graph_out({"nodes": [
        {"id": SECRET, "type": "task", "config": {"api_key": SECRET}}]})
    assert SECRET not in repr(graph)
    assert workflow_condition_truthy(EvilList()) is False
    evil = type("E", (), {"__eq__": lambda s, o: True})()
    assert workflow_condition_eq(evil, "approved") is False
    assert workflow_condition_eq("a", "a") is True


def test_property_hooks_fail_closed():
    class Exc(Exception):
        @property
        def status_code(self):
            raise RuntimeError(SECRET)

    status, code, _ = workflow_http_error_parts(Exc())
    assert (status, code) == (500, "workflow_failed")

    class Store:
        @property
        def create_approval(self):
            raise RuntimeError(SECRET)

    assert workflow_store_like(Store()) is False
    receipt = _audit_receipt(EvilDict(event_id=SECRET))
    assert SECRET not in repr(receipt)

    class Event:
        @property
        def event_id(self):
            raise RuntimeError(SECRET)

    assert SECRET not in repr(_audit_receipt(Event()))
    out = _approval_avatar_attribution(
        {"inputs": {"bot_id": SECRET, "task_id": "x" * 100000}})
    assert out == {}


def test_retry_and_bridge_results():
    assert _retry_policy(EvilDict(max_attempts=5)) == (1, 0)
    assert _retry_policy({"max_attempts": "5"}) == (1, 0)
    assert _retry_policy({"max_attempts": 3, "backoff_seconds": 2}) == (3, 2)

    class Mgr:
        def __init__(self, result, goal=None):
            self.result, self.goal = result, goal

        def create_and_execute_goal(self, **kw):
            return self.result

        def get_goal(self, goal_id):
            return self.goal

    def bridge(result, goal=None):
        item = GatewayExecutionBridge()
        item._manager = lambda: Mgr(result, goal)
        return item

    with pytest.raises(NodeFailure):
        bridge([]).submit_task(instruction="x", scope="", project_id="",
                               owner_account_id="", employee_name="")
    with pytest.raises(NodeFailure) as exc:
        bridge({"id": [SECRET]}).submit_task(
            instruction="x", scope="", project_id="",
            owner_account_id="", employee_name="")
    assert SECRET not in str(exc.value)
    with pytest.raises(NodeFailure):
        bridge({"id": "g", "state": "running"}, []).run_agent(
            instruction="x", scope="", project_id="", owner_account_id="",
            employee_name="", timeout_seconds=5)
    with pytest.raises(NodeFailure) as exc:
        bridge({"id": "g", "state": "running"},
               {"state": "failed", "error": {"k": SECRET}}).run_agent(
            instruction="x", scope="", project_id="", owner_account_id="",
            employee_name="", timeout_seconds=5)
    assert SECRET not in str(exc.value)
    out = bridge({"id": "g", "state": "running"},
                 {"state": "completed", "summary": {"k": SECRET},
                  "artifacts": [{"api_key": SECRET}, "ok"],
                  "tasks": [1]}).run_agent(
        instruction="x", scope="", project_id="", owner_account_id="",
        employee_name="", timeout_seconds=5)
    assert SECRET not in repr(out) and out["artifacts"] == ["ok"]


def test_run_context_and_next_node():
    ctx = _RunContext({
        "run_id": "r1", "space_id": ["x"],
        "definition": {"name": "n", "nodes": [
            {"id": "a"}, {"id": "a"}, {"bad": 1}, "x"]},
        "variables": EvilDict(), "inputs": {"x": 1}})
    assert list(ctx.by_id) == ["a"] and ctx.space_id == ""
    assert _next_node_id({"edges": [{"from": "a"}]}, {"id": "a"}, {}) is None
    assert _next_node_id(
        {"edges": [{"from": "a", "to": [SECRET]}]},
        {"id": "a"}, {}) is None
    assert _next_node_id(
        {"edges": [{"from": "a", "to": "b"}]}, {"id": "a"}, {}) == "b"
