"""dispatch-check-d guards: goal/tasks dispatch faces + exact types."""
import types

import pytest

SECRET = "sk-fake-secret-123"


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError(SECRET)


class EvilDict(dict):
    def get(self, *a):
        raise RuntimeError(SECRET)
    def items(self):
        raise RuntimeError(SECRET)


def test_dispatch_value_exact_types():
    from src.common.dispatch_value import (
        clean_dispatch_item, clean_dispatch_kwargs, clean_dispatch_spec,
        clean_dispatch_verdict, dispatch_last_message,
        judged_approval_state, judged_data_level, judged_dispatch_member,
        judged_dispatch_text)
    assert judged_dispatch_text(EvilStr("x")) == ""
    assert judged_dispatch_text(" ok ") == "ok"
    assert judged_approval_state(EvilStr("approved")) is None
    assert judged_data_level(EvilStr("internal")) is None
    with pytest.raises(ValueError):
        clean_dispatch_item(EvilDict(a=1))
    assert clean_dispatch_kwargs(EvilDict(a=1)) == {}
    assert judged_dispatch_member(EvilDict(id="a")) is None
    assert clean_dispatch_spec(EvilDict(id="a")) is None
    assert clean_dispatch_verdict(EvilDict(level="internal")) is None
    assert dispatch_last_message(EvilStr("hi")) == ""


def _fake_store(monkeypatch, calls):
    import src.integrations.paperclip.task_dispatch as td

    class FakeStore:
        def settled_claim_count(self, **kw):
            calls.append(("count", kw)); return 0
        def request_wake(self, **kw):
            calls.append(("wake", kw)); return {"wake_id": "w1"}
        def claim_dispatch(self, **kw):
            calls.append(("claim", kw))
            return {"claimed": True, "claim": {"run_id": "r1"}}
        def settle(self, **kw):
            calls.append(("settle", kw))
    monkeypatch.setattr(td, "get_dispatch_store", lambda: FakeStore())
    monkeypatch.setattr(td, "dispatch_enabled", lambda: True)


def test_goal_dispatch_claim_tampered_task(monkeypatch):
    from src.gateway.ai_management import AIStateManager
    calls = []
    _fake_store(monkeypatch, calls)
    mgr = object.__new__(AIStateManager)
    task = {"space_id": {"api_key": SECRET},
            "assignee": {"id": {"api_key": SECRET}},
            "human_hold": "false"}
    mgr.task_ledger = lambda: types.SimpleNamespace(
        get_task=lambda gid: task)
    run_id, space = mgr._goal_dispatch_claim("g1", "retry")
    assert (run_id, space) == ("r1", "")
    assert SECRET not in repr(calls)
    assert calls[-1][1]["approval_state"] == "approved"
    for bad in (["x"], {"assignee": "bob", "space_id": "s1"}):
        calls.clear()
        mgr.task_ledger = lambda b=bad: types.SimpleNamespace(
            get_task=lambda gid: b)
        mgr._goal_dispatch_claim("g1", "retry")  # no crash
        assert SECRET not in repr(calls)


def test_goal_dispatch_settle_garbage_entry(monkeypatch):
    from src.gateway.ai_management import AIStateManager
    calls = []
    _fake_store(monkeypatch, calls)
    for entry in ("boom", ["x"], {"state": {"x": 1}, "error": "e"},
                  {"state": "failed", "error": {"api_key": SECRET}}):
        calls.clear()
        AIStateManager._goal_dispatch_settle("r1", "s1", entry=entry)
        assert len(calls) == 1 and calls[0][0] == "settle", entry
        assert SECRET not in repr(calls)
    calls.clear()
    AIStateManager._goal_dispatch_settle(
        "r1", "s1", entry={"state": "running"})
    assert calls == []  # still running keeps live claim


def test_human_hold_gate_exact_bool(monkeypatch):
    from src.gateway.ai_management import AIStateManager, GoalWorkError
    mgr = object.__new__(AIStateManager)
    for task, blocked in (({"human_hold": "false"}, False),
                          ({"human_hold": 1}, False),
                          ({"human_hold": True}, True),
                          (None, False)):
        mgr.task_ledger = lambda t=task: types.SimpleNamespace(
            get_task=lambda gid: t)
        if blocked:
            with pytest.raises(GoalWorkError):
                mgr._human_hold_gate("g1")
        else:
            mgr._human_hold_gate("g1")
    mgr.task_ledger = lambda: types.SimpleNamespace(
        get_task=lambda gid: ["x"])
    with pytest.raises(GoalWorkError):  # garbage row fail-closed, no crash
        mgr._human_hold_gate("g1")
