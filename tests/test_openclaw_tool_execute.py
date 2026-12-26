"""OpenClaw B tool.execute host handler negative tests."""
from types import SimpleNamespace

import pytest

from src.dual_engine.host_callback import HostCallbackDispatcher
from src.dual_engine.host_tool_execute import make_tool_execute_handler
from src.dual_engine.runtime import RuntimeContractError


class FakeRegistry:
    def __init__(self, result=None):
        self.calls = []
        self.result = result or SimpleNamespace(
            success=True, output="done", error=None,
            timed_out=False, error_code=None)

    def execute(self, tool_id, inputs, **kw):
        self.calls.append((tool_id, inputs, kw))
        if tool_id == "unknown.tool":
            return SimpleNamespace(success=False, output=None,
                                   error="unknown tool unknown.tool",
                                   timed_out=False, error_code=None)
        return self.result


def req(tool="echo", args=None):
    return {"space_id": "s1", "employee_id": "emp1",
            "kind": "tool.execute",
            "payload": {"tool": tool, "args": args or {},
                        "category": "read", "tool_call_id": "tc1"}}


def test_switch_off_refuses():
    h = make_tool_execute_handler(lambda e: FakeRegistry(), enabled=False)
    with pytest.raises(RuntimeContractError) as e:
        h(req())
    assert e.value.reason == "tool_execute_disabled"


def test_execute_via_registry_principal_bound():
    reg = FakeRegistry()
    h = make_tool_execute_handler(lambda e: reg, enabled=True)
    out = h(req(args={"x": 1}))
    assert out["text"] == "done" and out["details"]["success"] is True
    assert reg.calls[0][2]["principal_id"] == "emp1"
    assert reg.calls[0][2]["correlation_id"] == "tc1"


def test_unknown_tool_failure_not_faked():
    h = make_tool_execute_handler(lambda e: FakeRegistry(), enabled=True)
    out = h(req(tool="unknown.tool"))
    assert out["details"]["success"] is False
    assert "unknown tool" in out["text"]


def test_timeout_mapped():
    reg = FakeRegistry(SimpleNamespace(
        success=False, output=None, error="timed out",
        timed_out=True, error_code="timeout"))
    h = make_tool_execute_handler(lambda e: reg, enabled=True)
    out = h(req())
    assert out["details"] == {"success": False, "timed_out": True,
                              "error_code": "timeout"}


def test_bad_args_refused():
    h = make_tool_execute_handler(lambda e: FakeRegistry(), enabled=True)
    with pytest.raises(RuntimeContractError):
        h(req(args=["nope"]))


def test_dispatcher_cross_space_and_budget_gates():
    reg = FakeRegistry()
    d = HostCallbackDispatcher(
        space_id="s1", employee_id="emp1",
        handlers={"tool.execute": make_tool_execute_handler(
            lambda e: reg, enabled=True)},
        budget_checker=lambda r: True)
    frame = {"type": "host.request", "id": "hc-1",
             "kind": "tool.execute", "space_id": "other",
             "employee_id": "emp1",
             "payload": {"tool": "echo", "args": {},
                         "category": "read"}}
    assert d.handle(frame)["error"]["reason"] == "cross_space"
    assert reg.calls == []
    frame["space_id"] = "s1"
    frame["id"] = "hc-2"
    assert d.handle(frame)["ok"] is True
    # replay refused, no double execution
    assert d.handle(frame)["error"]["reason"] == "frame_replayed"
    assert len(reg.calls) == 1
