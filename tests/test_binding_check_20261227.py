"""Binding-check guard: pump binding shapes fail closed (20261227).

Probe-proved defects in src/ai/pump_binding.py: container bot_id /
approval_id / goal text str()-ified (secret repr) into the employee
loader, probation check and goal executor; probation verdict
``allowed=1/"yes"/"on"`` read as allow; governance verdict
``allowed="false"`` / garbage verdict / control exception read as
allow (estop bypass); non-dict item/verdict/out crashed the gate and
executor; garbage token counts crashed int().
"""
from __future__ import annotations

import pytest

from src.ai import pump_binding as pb

SECRET = "sk-fake-secret-123"


class _Emp:
    def __init__(self, record=None):
        self.probation = record


def _gate(verdict, loader=None, saver=None):
    return pb.build_probation_gate(
        employee_loader=loader or (lambda key: None),
        employee_saver=saver or (lambda emp: None),
        check_dispatch_fn=lambda rec, key, approval_id=None: verdict)


def test_probation_gate_item_shapes_fail_closed():
    seen = []
    gate = pb.build_probation_gate(
        employee_loader=lambda key: seen.append(key) or None,
        employee_saver=lambda emp: None,
        check_dispatch_fn=lambda rec, key, approval_id=None: {
            "allowed": True, "reason": "ok"})
    # Container / huge / newline bot identity: never repr-looked-up,
    # never legacy-allowed.
    for item in ({"bot_id": {"api_key": SECRET}},
                 {"bot_id": "x" * 100000},
                 {"bot_id": "bot\nname"},
                 {"bot_id": 123},
                 ["bot_id"], "item", None):
        out = gate(item)
        assert out["allow"] is False, item
        assert SECRET not in repr(out)
    assert seen == []
    # No bot named at all keeps the legacy allow.
    assert gate({"title": "x"}) == {"allow": True, "reason": "no_bot_named",
                                    "approval_id": None}
    # Evil dict subclass hooks never run.
    class Evil(dict):
        def get(self, key, default=None):
            raise RuntimeError(SECRET)
    assert gate(Evil())["allow"] is False
    # Loader failure is not "no record": fail closed, no echo.
    def boom(key):
        raise RuntimeError(SECRET)
    out = _gate({"allowed": True}, loader=boom)({"bot_id": "b1"})
    assert out["allow"] is False and SECRET not in repr(out)
    # Container approval slip never reaches the probation check.
    seen_ids = []
    gate = pb.build_probation_gate(
        employee_loader=lambda key: _Emp({"stage": "probation"}),
        employee_saver=lambda emp: None,
        check_dispatch_fn=lambda rec, key, approval_id=None: (
            seen_ids.append(approval_id)
            or {"allowed": False, "reason": "wait"}))
    out = gate({"bot_id": "b2",
                "probation_approval_id": {"api_key": SECRET}})
    assert out["allow"] is False
    # Garbage slip denies before consult, never masked (c).
    assert seen_ids == []


def test_probation_verdict_shapes_fail_closed():
    for allowed in (1, "yes", "on", "false", ["x"], None):
        out = _gate({"allowed": allowed,
                     "reason": {"api_key": SECRET},
                     "approval_id": {"x": SECRET}})({"bot_id": "b1"})
        assert out["allow"] is False, allowed
        assert SECRET not in repr(out)
    # Non-dict verdict / check crash: defer, never crash, never allow.
    assert _gate("allowed")({"bot_id": "b1"})["allow"] is False

    def boom(rec, key, approval_id=None):
        raise RuntimeError(SECRET)
    gate = pb.build_probation_gate(
        employee_loader=lambda key: None,
        employee_saver=lambda emp: None, check_dispatch_fn=boom)
    out = gate({"bot_id": "b1"})
    assert out["allow"] is False and SECRET not in repr(out)
    # mutated only on true True: "false" must not trigger a persist.
    saved = []
    gate = pb.build_probation_gate(
        employee_loader=lambda key: _Emp({"stage": "probation"}),
        employee_saver=lambda emp: saved.append(emp),
        check_dispatch_fn=lambda rec, key, approval_id=None: {
            "allowed": False, "reason": "wait", "mutated": "false",
            "approval_id": "ap-1"})
    out = gate({"bot_id": "b2"})
    assert out["allow"] is False and out["approval_id"] == "ap-1"
    assert saved == []
    # Legit verdict still passes through judged.
    out = _gate({"allowed": True, "reason": "promoted"})({"bot_id": "b1"})
    assert out == {"allow": True, "reason": "promoted", "approval_id": None}


def test_governance_gate_fail_closed():
    inner_calls = []

    def inner(item):
        inner_calls.append(item)
        return {"allow": True, "reason": "inner"}

    class Ctl:
        def __init__(self, verdict=None, boom=False):
            self.verdict, self.boom = verdict, boom

        def check_execution(self, *, bot_key="", task_id=""):
            if self.boom:
                raise RuntimeError(SECRET)
            return self.verdict

    # allowed="false"/1/garbage/exception never bypasses the estop gate.
    for ctl in (Ctl({"allowed": "false", "blocked_by": "emergency_stop"}),
                Ctl({"allowed": 1}),
                Ctl(["x"]), Ctl(None), Ctl(boom=True)):
        out = pb.build_governance_gate(inner, control=ctl)({"bot_id": "b"})
        assert out["allow"] is False, ctl.verdict
        assert SECRET not in repr(out)
    assert inner_calls == []
    # Real block: judged reason, no container riding.
    out = pb.build_governance_gate(
        inner, control=Ctl({"allowed": False,
                            "blocked_by": {"api_key": SECRET},
                            "reason": {"api_key": SECRET}}))({"bot_id": "b"})
    assert out["allow"] is False and SECRET not in repr(out)
    out = pb.build_governance_gate(
        inner, control=Ctl({"allowed": False,
                            "blocked_by": "emergency_stop",
                            "reason": "stop"}))({"bot_id": "b"})
    assert out["allow"] is False
    assert out["reason"] == "governance_emergency_stop"
    # Real allow reaches inner; garbage inner verdict fails closed.
    gate = pb.build_governance_gate(inner, control=Ctl({"allowed": True}))
    assert gate({"bot_id": "b"})["allow"] is True
    gate = pb.build_governance_gate(
        lambda item: "yes", control=Ctl({"allowed": True}))
    assert gate({"bot_id": "b"})["allow"] is False
    gate = pb.build_governance_gate(
        lambda item: {"allow": "false"}, control=Ctl({"allowed": True}))
    assert gate({"bot_id": "b"})["allow"] is False
    # Non-dict item never reaches inner as an allow.
    assert pb.build_governance_gate(
        inner, control=Ctl({"allowed": True}))("item")["allow"] is False


def test_executor_item_and_out_shapes(monkeypatch):
    import src.tasks.agent_goal as ag

    calls = []

    def fake_goal(text, *, bot_id="", owner_account_id="", runner=None,
                  submit_to_queue=True):
        calls.append((text, bot_id, owner_account_id))
        return {"status": "completed", "result_text": "done",
                "goal_id": "g1", "tokens_used": 5,
                "aggregate": {"usage_total": {
                    "tokens_in": 2, "tokens_out": 3, "calls": 1}}}

    monkeypatch.setattr(ag, "execute_agent_goal", fake_goal)
    ex = pb.build_orchestrator_executor()
    # Container goal/bot/owner: never executed as repr text.
    for item in ({"description": {"api_key": SECRET}},
                 {"description": "goal", "bot_id": {"x": SECRET}},
                 {"description": "goal", "owner_account_id": ["o"]},
                 {"description": "y" * 500000},
                 {"description": "   "}, "item", None):
        out = ex(item, "route")
        assert out["status"] == "failed", item
        assert SECRET not in repr(out)
    assert calls == []
    out = ex({"description": "real goal", "bot_id": "bot-a",
              "owner_account_id": "owner"}, "route")
    assert out["status"] == "completed" and out["output"] == "done"
    assert out["usage"] == {"total_tokens": 5, "tokens_in": 2,
                            "tokens_out": 3, "calls": 1}
    assert calls == [("real goal", "bot-a", "owner")]
    # Garbage executor outcome: judged, never int() crash / riding.
    monkeypatch.setattr(ag, "execute_agent_goal", lambda *a, **k: {
        "status": "completed", "result_text": {"api_key": SECRET},
        "goal_id": {"x": 1}, "tokens_used": "abc",
        "aggregate": {"usage_total": {"tokens_in": -5,
                                      "tokens_out": True,
                                      "calls": 10 ** 30}}})
    out = ex({"description": "goal"}, "route")
    assert SECRET not in repr(out)
    assert out["usage"] == {"total_tokens": 0, "tokens_in": 0,
                            "tokens_out": 0, "calls": 0}
    monkeypatch.setattr(ag, "execute_agent_goal", lambda *a, **k: "done")
    assert ex({"description": "goal"}, "route")["status"] == "failed"


def test_binding_builders_judge_callables():
    with pytest.raises(TypeError):
        pb.build_probation_gate(employee_loader="loader")
    with pytest.raises(TypeError):
        pb.build_governance_gate("inner")
    with pytest.raises(TypeError):
        pb.build_orchestrator_executor(runner="runner")
    with pytest.raises(TypeError):
        pb.bind_gateway_pump({"executor": None})
