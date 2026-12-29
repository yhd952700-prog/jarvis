"""Cognee audit guard: memory operation judgement sole authority."""
from src.common.memory_value import (
    judged_memory_operation, memory_operation_may_run)


def test_exact_ops_and_scopes():
    assert judged_memory_operation("remember", "permanent") == {
        "op": "remember", "scope": "permanent", "session_id": None,
        "target": None}
    v = judged_memory_operation("recall", "session", session_id="chat_1")
    assert v["scope"] == "session" and v["session_id"] == "chat_1"
    assert memory_operation_may_run(v) is True


def test_garbage_op_or_scope_refused():
    for op in ("Remember", "REMEMBER", "remember ", "remembеr", "", None, 1, True):
        assert judged_memory_operation(op, "permanent") is None
    for scope in ("Session", "global", "", None, 0):
        assert judged_memory_operation("recall", scope) is None


def test_session_requires_exact_id_permanent_forbids_it():
    assert judged_memory_operation("remember", "session") is None
    assert judged_memory_operation(
        "remember", "session", session_id="") is None
    assert judged_memory_operation(
        "remember", "session", session_id=123) is None
    assert judged_memory_operation(
        "remember", "permanent", session_id="chat_1") is None


def test_forget_requires_one_exact_target():
    assert judged_memory_operation("forget", "permanent") is None
    v = judged_memory_operation(
        "forget", "permanent", target={"item": "m1"})
    assert v["target"] == {"item": "m1"}
    v = judged_memory_operation(
        "forget", "permanent", target={"dataset": "main"})
    assert v["target"] == {"dataset": "main"}
    v = judged_memory_operation(
        "forget", "permanent", target={"all": True})
    assert v["target"] == {"all": True}
    # ambiguous / garbage never widens to all
    for t in ({"item": "m1", "dataset": "main"}, {"all": True, "item": "m1"},
              {"all": "true"}, {"all": 1}, {"item": ""}, {"item": 1},
              {"unknown": "x"}, {}, "all", True, 1):
        assert judged_memory_operation(
            "forget", "permanent", target=t) is None
    # non-forget ops take no target
    assert judged_memory_operation(
        "remember", "permanent", target={"all": True}) is None
    assert memory_operation_may_run({"op": "forget"}) is False
    assert memory_operation_may_run(None) is False
