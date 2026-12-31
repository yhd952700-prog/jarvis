"""binding-check-d: alias-face garbage/conflict, verdict shadow keys,
fabricated usage total, slip/task shadow faces, edge-punctuation
identity legacy bypass. Probe temp-only, fake secret."""
from src.ai import pump_binding as pb
from src.common.binding_value import (
    bot_key_state, executor_item_or_none, executor_out_or_none,
    gate_verdict_or_none, governance_block_or_none, judged_id_or_none)

SECRET = "ghp_" + "A" * 36
ZERO = {"total_tokens": 0, "tokens_in": 0, "tokens_out": 0, "calls": 0}


def test_edge_punctuation_identity_not_legacy_bypass():
    for bad in (".alice", "-alice", "alice-", "_alice", "alice_",
                "!alice", "(alice)", "[alice]", "alice,", "'alice'",
                "#alice", "@alice", "a..b", "alice..bob"):
        assert judged_id_or_none(bad) is None, bad
        assert bot_key_state({"bot_id": bad})[0] == "invalid", bad
    for good in ("alice", "llama3:8b", "café", "bot-a", "a.b",
                 "alice@example.com", "员工甲"):
        assert judged_id_or_none(good) == good, good

    class Emp:
        probation = {"status": "probation"}

    gate = pb.build_probation_gate(
        employee_loader=lambda k: Emp() if k == "alice" else None,
        employee_saver=lambda e: None,
        check_dispatch_fn=lambda rec, k, approval_id=None: {
            "allowed": rec is None, "reason": "x"})
    assert gate({"bot_id": ".alice"})["allow"] is False
    assert gate({"bot_id": "alice"})["allow"] is False


def test_alias_faces_garbage_and_conflict_refuse():
    # Garbage name face beside a valid id rode other consumers.
    assert bot_key_state(
        {"bot_id": "bob", "employee_name": {"x": SECRET}})[0] == "invalid"
    assert bot_key_state(
        {"bot_id": "bob", "bot": [SECRET]})[0] == "invalid"
    # Two name faces naming different people conflict.
    assert bot_key_state(
        {"employee_name": "alice", "bot": "bob"})[0] == "invalid"
    assert bot_key_state(
        {"bot_id": "bot-a", "employee_name": "Alice"}) == (
            "named", "bot-a")
    # Garbage goal alias face beside valid description refuses.
    assert executor_item_or_none(
        {"description": "do x", "title": {"x": SECRET}}) is None
    assert executor_item_or_none(
        {"description": "do x", "goal": [SECRET]}) is None
    assert executor_item_or_none(
        {"description": "do x", "title": "short"})["goal_text"] == "do x"
    # Owner alias face (bot_patrol reads goal.owner): conflict and
    # garbage refuse, alias alone is the owner, never ownerless.
    assert executor_item_or_none(
        {"description": "do x", "owner_account_id": "alice",
         "owner": "bob"}) is None
    assert executor_item_or_none(
        {"description": "do x", "owner": {"x": SECRET}}) is None
    assert executor_item_or_none(
        {"description": "do x", "owner": "bob"}
    )["owner_account_id"] == "bob"


def test_verdict_shadow_keys_refuse():
    # Shadow allowed=False beside exact True passed the estop gate.
    assert governance_block_or_none(
        {"allowed": True, "ａｌｌｏｗｅｄ": False})["allowed"] is False
    assert governance_block_or_none(
        {"allowed": False, "blocked_by": "alice",
         "ｂｌｏｃｋｅｄ＿ｂｙ": "bob"})["blocked_by"] == "unavailable"
    assert gate_verdict_or_none(
        {"allowed": True, "ａｌｌｏｗｅｄ": False}) is None
    assert gate_verdict_or_none(
        {"allowed": True, "ｍｕｔａｔｅｄ": True}) is None
    assert gate_verdict_or_none({"allowed": True})["allow"] is True
    assert governance_block_or_none({"allowed": True}) is None


def test_usage_total_without_calls_fabricated():
    # Producer derives tokens_used from aggregate.usage_total; a
    # bare total with zero calls is fabricated budget record.
    out = executor_out_or_none(
        {"status": "completed", "result_text": "ok",
         "tokens_used": 999999}, "r")
    assert out["usage"] == ZERO
    out = executor_out_or_none(
        {"status": "completed", "result_text": "ok",
         "tokens_used": 15,
         "aggregate": {"ｕｓａｇｅ＿ｔｏｔａｌ": {
             "tokens_in": 10, "tokens_out": 5, "calls": 1}}}, "r")
    assert out["usage"] == ZERO
    out = executor_out_or_none(
        {"status": "completed", "result_text": "ok",
         "tokens_used": 15,
         "aggregate": {"usage_total": {
             "tokens_in": 10, "tokens_out": 5, "calls": 1,
             "ｔｏｋｅｎｓ＿ｉｎ": 999}}}, "r")
    assert out["usage"] == ZERO
    out = executor_out_or_none(
        {"status": "completed", "result_text": "ok",
         "tokens_used": 15,
         "aggregate": {"usage_total": {
             "tokens_in": 10, "tokens_out": 5, "calls": 1}}}, "r")
    assert out["usage"]["total_tokens"] == 15
    out = executor_out_or_none(
        {"status": "completed", "result_text": "ok",
         "tokens_used": 0}, "r")
    assert out["usage"] == ZERO


def test_outcome_error_output_faces_conflict():
    out = executor_out_or_none(
        {"status": "completed", "result_text": "ok",
         "error": SECRET}, "r")
    assert out["status"] == "failed" and SECRET not in repr(out)
    out = executor_out_or_none(
        {"status": "completed", "result_text": "ok",
         "output": "different"}, "r")
    assert out["status"] == "failed"
    out = executor_out_or_none(
        {"status": "completed", "result_text": "ok",
         "output": "ok", "error": None}, "r")
    assert out["status"] == "completed"


def test_slip_and_task_shadow_faces_defer():
    class Emp:
        probation = {"status": "probation"}

    seen = []

    def check(rec, k, approval_id=None):
        seen.append(approval_id)
        return {"allowed": approval_id == "slip-9", "reason": "x"}

    gate = pb.build_probation_gate(
        employee_loader=lambda k: Emp(),
        employee_saver=lambda e: None, check_dispatch_fn=check)
    # Shadow slip key was ignored and a fresh consult ran slip-less.
    out = gate({"bot_id": "bob",
                "ｐｒｏｂａｔｉｏｎ＿ａｐｐｒｏｖａｌ＿ｉｄ": "slip-9"})
    assert out["allow"] is False and seen == []
    # Alias face conflict defers; alias alone is the slip.
    out = gate({"bot_id": "bob", "probation_approval_id": "slip-9",
                "approval_id": "slip-10"})
    assert out["allow"] is False and seen == []
    out = gate({"bot_id": "bob", "approval_id": "slip-9"})
    assert out["allow"] is True and seen == ["slip-9"]

    tasks = []

    class Ctl:
        def check_execution(self, bot_key, task_id):
            tasks.append(task_id)
            return {"allowed": True}

    gov = pb.build_governance_gate(
        lambda item: {"allowed": True}, control=Ctl())
    # Shadow goal_id read task-less, bypassing per-task pause.
    out = gov({"bot_id": "bob", "ｇｏａｌ＿ｉｄ": "goal-1"})
    assert out["allow"] is False and tasks == []
    out = gov({"bot_id": "bob", "goal_id": "goal-1", "id": "queue-9"})
    assert out["allow"] is True and tasks == ["goal-1"]
