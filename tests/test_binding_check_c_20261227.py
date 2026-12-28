"""binding-check-c guards: evil status hook, NFD shadow identity,
CGJ free text, governance/probation garbage masking, slip cache
reuse, goal attribution, fabricated usage."""
from src.common.binding_value import (
    bot_key_state,
    executor_item_or_none,
    executor_out_or_none,
    judged_id_or_none,
)
from src.ai.pump_binding import (
    build_governance_gate,
    build_orchestrator_executor,
    build_probation_gate,
)


class _EvilStr(str):
    def __eq__(self, other):
        raise RuntimeError("secret-eq-hook")

    __hash__ = str.__hash__


def test_evil_status_hook_never_runs():
    out = executor_out_or_none(
        {"status": _EvilStr("completed"), "result_text": "ok"}, "r")
    assert out["status"] == "failed"
    assert "secret" not in repr(out)


def test_nfd_identity_folds_to_nfc():
    assert judged_id_or_none("cafe\u0301") == "caf\u00e9"
    assert bot_key_state({"bot_id": "cafe\u0301"}) == (
        "named", "caf\u00e9")


def test_cgj_free_text_refused_emoji_vs_kept():
    assert executor_item_or_none(
        {"description": "do\u034f it", "bot_id": "b1"}) is None
    out = executor_out_or_none(
        {"status": "completed", "result_text": "ok\u034f"}, "r")
    assert out["status"] == "failed"
    ok = executor_out_or_none(
        {"status": "completed", "result_text": "ok \u2764\ufe0f"}, "r")
    assert ok["status"] == "completed"


def test_governance_invalid_identity_never_inner_allows():
    class _Control:
        def check_execution(self, **kw):
            return {"allowed": True}

    gate = build_governance_gate(
        lambda item: {"allow": True, "reason": "inner"},
        control=_Control())
    assert gate({"bot_id": {"x": 1}, "goal_id": "g1"})["allow"] is False
    assert gate({"bot_id": "alice", "goal_id": {"x": 1},
                 "id": "other"})["allow"] is False
    assert gate({"bot_id": "alice", "goal_id": "g1"})["allow"] is True


def test_probation_garbage_slip_not_masked_and_allow_not_cached():
    calls = []

    def check(record, bot, approval_id=None):
        calls.append(approval_id)
        return {"allowed": True, "reason": "ok",
                "approval_id": "slip-9", "mutated": False}

    class _Emp:
        probation = {"stage": "probation"}

    gate = build_probation_gate(
        employee_loader=lambda k: _Emp(),
        employee_saver=lambda e: None, check_dispatch_fn=check)
    bad = gate({"bot_id": "alice",
                "probation_approval_id": {"secret": 1}})
    assert bad["allow"] is False
    assert calls == []
    assert gate({"bot_id": "alice"})["allow"] is True
    assert gate({"bot_id": "alice"})["allow"] is True
    # Allowed slip was never cached/replayed into a later consult.
    assert calls == [None, None]


def test_executor_goal_attribution_and_usage_reconciliation():
    out = executor_out_or_none(
        {"status": "completed", "result_text": "ok",
         "aggregate": {"usage_total": {"calls": 999}}}, "r")
    assert out["usage"]["calls"] == 0

    import src.tasks.agent_goal as agent_goal
    orig = agent_goal.execute_agent_goal
    agent_goal.execute_agent_goal = lambda *a, **k: {
        "status": "completed", "result_text": "done",
        "goal_id": "other-goal"}
    try:
        executor = build_orchestrator_executor()
        got = executor(
            {"description": "do it", "bot_id": "b1",
             "goal_id": "real-goal"}, "route")
    finally:
        agent_goal.execute_agent_goal = orig
    assert got["goal_id"] == "real-goal"
