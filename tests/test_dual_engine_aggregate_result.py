"""Dual-engine aggregate result core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.aggregate_result as contract

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _task(tid, status="pending", result=None, error=None, **meta):
    from src.ai.goal_task_graph import TaskNode, GraphTaskStatus

    task = TaskNode(id=tid, description=tid, result=result, error=error)
    task.status = GraphTaskStatus(status)
    task.metadata.update(meta)
    return task


def test_aggregate_through_ts_core(ts_core):
    from src.ai.orchestration import aggregate

    tasks = [
        _task("t1", "completed", result="done", bot_id="b1",
              bot_name="Bee", attempts=[1]),
        _task("t2", "failed", cancelled=True),
        _task("t3", "failed", error="boom"),
    ]
    usage = {
        "tokens_in": 30, "tokens_out": "12", "calls": 2.9,
        "by_label": {"task:t1": {"tokens_in": 10, "tokens_out": 4,
                                 "model": "m1"}},
    }
    out = aggregate("g1", "goal", tasks, synthesis="syn",
                    usage_snapshot=usage)
    assert out["status"] == "partial"
    assert (out["completed"], out["failed"], out["skipped"]) == (1, 1, 1)
    assert out["items"][0]["status"] == "completed"
    assert out["items"][0]["output"] == "done"
    assert out["items"][0]["usage"] == {
        "tokens_in": 10, "tokens_out": 4, "model": "m1"}
    assert out["items"][1]["status"] == "skipped"
    assert out["items"][2]["status"] == "failed"
    assert out["usage_total"]["tokens_in"] == 30
    assert out["usage_total"]["tokens_out"] == 12
    assert out["usage_total"]["calls"] == 2
    # result-check: cleaned copy, never the live by_label alias
    assert out["usage_total"]["by_label"] == usage["by_label"]
    assert out["usage_total"]["by_label"] is not usage["by_label"]


def test_aggregate_empty_and_errors(ts_core):
    from src.ai.orchestration import aggregate

    out = aggregate("g", "goal", [])
    assert out["status"] == "failed"
    assert out["usage_total"] == {
        "tokens_in": 0, "tokens_out": 0, "calls": 0, "by_label": {}}
    with pytest.raises(ValueError, match="aggregate judgement error"):
        aggregate("g", "goal", [_task("t1", "completed")],
                  usage_snapshot={"by_label": {"task:t1": {
                      "tokens_in": "x"}}})
    with pytest.raises(AttributeError):
        aggregate("g", "goal", [_task("t1", "completed")],
                  usage_snapshot={"by_label": []})
    with pytest.raises(OverflowError):
        aggregate("g", "goal", [],
                  usage_snapshot={"calls": float("inf")})


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.aggregate_result as contract
    from src.ai.orchestration import aggregate
    from src.dual_engine.computer import SidecarUnavailableError

    class _Down:
        def call(self, method, space_id, payload):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(RuntimeError, match="aggregate result core unavailable"):
        aggregate("g", "goal", [_task("t1", "completed")])
