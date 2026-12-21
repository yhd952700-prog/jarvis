"""Dual-engine usage grouping core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.usage_grouping import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.usage_grouping as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


EVENTS = [
    {"correlation_id": "goal:1:task:task-9", "session_id": "goal:1",
     "actor": "alice", "model": "m1", "tokens_in": 10,
     "tokens_out": 5, "cost": 1.5},
    {"correlation_id": "x:task:task-9:y", "session_id": "sess-1",
     "actor": "alice", "model": "m2", "tokens_in": 10,
     "tokens_out": 5, "cost": None},
    {"correlation_id": "", "session_id": "workbench-bot-b",
     "actor": "alice", "model": "m1", "tokens_in": 3,
     "tokens_out": 2, "cost": 9.0},
    {"correlation_id": "", "session_id": "", "actor": "",
     "model": "", "tokens_in": 0, "tokens_out": 0, "cost": 0.25},
]


def test_group_tasks_through_ts_core(ts_core):
    from src.dual_engine.usage_grouping import judge_group_tasks

    items = judge_group_tasks(EVENTS)
    assert [i["task_id"] for i in items] == [
        "workbench-bot-b", "unknown", "task-9"]
    task9 = items[2]
    assert task9["source"] == "correlation_task"
    assert task9["name"] == "task-9"
    assert task9["model"] == "m1"
    assert task9["models"] == ["m1", "m2"]
    assert task9["calls"] == 2
    assert task9["total_tokens"] == 30
    assert task9["cost"] is None
    assert task9["cost_known_part"] == 1.5
    assert task9["unknown_models"] == ["m2"]
    assert items[1]["source"] == "unknown"


def test_group_bots_and_rollup_through_ts_core(ts_core):
    from src.dual_engine.usage_grouping import (
        judge_bot_ids,
        judge_group_bots,
        judge_model_calls,
        judge_model_group,
        judge_rollup,
    )

    bots = judge_group_bots(EVENTS)
    assert [b["bot_id"] for b in bots] == ["", "alice", "bot-b"]
    assert bots[2]["source"] == "workbench_session"
    assert bots[1]["cost"] is None
    assert judge_bot_ids(EVENTS) == ["alice", "alice", "bot-b", ""]
    rollup = judge_rollup(EVENTS)
    assert rollup["cost"] is None
    assert rollup["cost_known_part"] == 10.75
    assert rollup["unknown_models"] == ["m2"]
    grouped = judge_model_group(EVENTS)
    assert grouped["calls"] == 4
    assert grouped["tokens_in"] == 23
    assert [m["model"] for m in grouped["by_model"]] == ["", "m1", "m2"]
    assert judge_model_calls(EVENTS) == {"m1": 2, "m2": 1, "": 1}


def test_conversion_errors_keep_python_class(ts_core):
    from src.dual_engine.usage_grouping import (
        judge_group_tasks,
        judge_rollup,
    )

    with pytest.raises(ValueError, match="invalid literal"):
        judge_group_tasks([{"tokens_in": "x"}])
    with pytest.raises(ValueError, match="float"):
        judge_rollup([{"cost": "x", "model": "m"}])
    with pytest.raises(TypeError, match="float"):
        judge_rollup([{"cost": object(), "model": "m"}])


def test_space_envelope_explicit_space(ts_core):
    from src.dual_engine.usage_grouping import judge_rollup

    out = judge_rollup(EVENTS, space_id="space-a")
    assert out["cost_known_part"] == 10.75
