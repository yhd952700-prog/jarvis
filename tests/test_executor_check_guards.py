"""Executor-check guards (2026-12-26).

Registration: docs/EXECUTOR-CHECK-20261226.md
Scope: kernel ActionExecutor / Action / ActionResult shape judgement
(tool-check tools executor, shell-check local_executor not redone).
"""
import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="jarvis_executor_check_")
os.environ.setdefault("AUDIT_DB_PATH", os.path.join(_TMP, "audit_store.db"))
os.environ.setdefault("JARVIS_AUDIT_DB_PATH", os.path.join(_TMP, "audit_store.db"))

from src.kernels.execution import (  # noqa: E402
    Action,
    ActionExecutor,
    ActionResult,
    capability_has_hard_side_effects,
    capability_is_reentrant,
    make_action_id,
)


def _action(**kw):
    base = dict(
        id="a1", task_id="t1", capability_id="file_write",
        capability_namespace="kernel", inputs={"path": "x.txt"},
        correlation_id="corr-1", scope="L1", timeout_seconds=30,
    )
    base.update(kw)
    return Action(**base)


def test_success_verdict_only_true_bool():
    for verdict in ("false", "0", "true", 1, ["x"], {"ok": 1}):
        result = ActionExecutor(
            capability_executor=lambda c, i, v=verdict: {"success": v}
        ).execute(_action())
        assert result.success is False, verdict
    ok = ActionExecutor(
        capability_executor=lambda c, i: {"success": True}
    ).execute(_action())
    assert ok.success is True
    failed = ActionExecutor(
        capability_executor=lambda c, i: {
            "success": False, "error": {"a": 1}, "code": ["E"],
        }
    ).execute(_action())
    assert failed.success is False
    assert "{" not in (failed.error or "")
    assert failed.error_code is None


def test_action_shape_garbage_refused_zero_calls():
    calls = []

    def executor(cap, inputs):
        calls.append(cap)
        return {"success": True}

    for over in (
        {"scope": "banana"}, {"scope": ["L1"]}, {"scope": None},
        {"inputs": ["x"]}, {"inputs": "x"}, {"inputs": {1: "x"}},
        {"capability_id": ["file_write"]}, {"id": ["a"]},
        {"task_id": ""}, {"correlation_id": {"x": 1}},
        {"agent_claimed": "false"}, {"assigned_agent": ["ghost"]},
        {"timeout_seconds": "x"}, {"timeout_seconds": True},
        {"timeout_seconds": 1.9}, {"timeout_seconds": -5},
        {"timeout_seconds": 10 ** 9},
    ):
        result = ActionExecutor(capability_executor=executor).execute(
            _action(**over))
        assert result.success is False, over
    assert calls == []


def test_inputs_not_live_alias():
    seen = {}

    def executor(cap, inputs):
        seen.update(inputs)
        inputs["nested"]["y"] = 99
        return {"success": True}

    action = _action(inputs={"nested": {"y": 1}})
    result = ActionExecutor(capability_executor=executor).execute(action)
    assert result.success is True
    assert action.inputs == {"nested": {"y": 1}}


def test_agent_claimed_false_string_not_unattributed():
    result = ActionExecutor(
        capability_executor=lambda c, i: {"success": True}
    ).execute(_action(assigned_agent="ghost", agent_claimed=False))
    assert result.success is True
    assert "agent_attribution" not in result.output


def test_action_result_direct_construction_judged():
    assert ActionResult(action_id="a", success="false").success is False
    assert ActionResult(action_id="a", success=True).success is True
    assert ActionResult(action_id=["a"], success=True).action_id == ""
    result = ActionResult(
        action_id="a", success=False, error={"x": 1},
        error_code=["E"], retryable="false", timed_out="false",
        duration_ms="x", retry_count=-3,
    )
    assert result.error is None
    assert result.error_code is None
    assert result.retryable is None
    assert result.timed_out is False
    assert result.duration_ms == 0
    assert result.retry_count == 0


def test_make_action_id_and_capability_lists_judged():
    assert make_action_id("g", "t", attempt=2).endswith("-2")
    for bad in ("2", True, -5, 1.5, None):
        assert make_action_id("g", "t", attempt=bad).endswith("-0"), bad
    # execution-check-b: garbage pairs no longer collapse onto the
    # empty pair's ledger key.
    assert make_action_id(["g"], {"x": 1}) != make_action_id("", "")
    assert capability_is_reentrant(["file_write"]) is False
    assert capability_has_hard_side_effects({"x": 1}) is False
    assert capability_is_reentrant(None) is False
