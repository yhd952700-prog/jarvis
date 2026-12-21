"""Dual-engine assignment select core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.assignment_select as contract

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _task(tid, task_type="general", **meta):
    from src.ai.goal_task_graph import TaskNode

    task = TaskNode(id=tid, description=tid, task_type=task_type)
    task.metadata.update(meta)
    return task


def test_select_through_ts_core(ts_core):
    from src.ai.orchestration import select_assignments

    members = [
        {"id": "b", "job": "市场调研"},
        {"id": "a", "job": "文案编辑", "reputation_posterior": 0.9},
    ]
    tasks = [
        _task("t1", "research"),
        _task("t2"),
        _task("t3", "writing", bot_id="ghost"),
        _task("t4", kind="synthesis"),
    ]
    assert select_assignments(tasks, members) == {
        "t1": "b", "t2": "a", "t3": None}
    assert tasks[0].metadata["select_reason"] == "岗位直配"
    assert tasks[1].metadata["select_reason"] == "信誉负载兜底"
    assert tasks[2].metadata["bot_id"] is None
    assert tasks[2].metadata["select_reason"] == "预绑定执行者不在成员池"
    assert "select_reason" not in tasks[3].metadata


def test_chooser_and_substitute_through_ts_core(ts_core):
    from src.ai.orchestration import find_substitute, select_assignments

    members = [
        {"id": "b", "job": "市场调研"},
        {"id": "a", "job": "情报搜索"},
    ]
    tasks = [_task("t1", "research")]
    picked = select_assignments(
        tasks, members, chooser=lambda task, cands: cands[-1]["id"])
    assert picked == {"t1": "a"}
    assert tasks[0].metadata["select_reason"] == "Lead 选人"
    with pytest.raises(KeyError):
        select_assignments(
            [_task("t2", "research")], members,
            chooser=lambda task, cands: "ghost")
    assert find_substitute(_task("t3", "research"), members, ["b"], None) == "a"
    assert find_substitute(
        _task("t4", "research"), members, ["a", "b"], None) is None


def test_task_types_mirror_matches_core(ts_core):
    from src.ai.orchestration import ORCHESTRATION_TASK_TYPES, select_assignments

    assert ORCHESTRATION_TASK_TYPES == (
        "research", "writing", "data", "review", "tool", "general")
    # Each mirrored type judges through the core without error.
    for task_type in ORCHESTRATION_TASK_TYPES:
        assert select_assignments(
            [_task("t", task_type)], [{"id": "a", "job": "x"}]) == {"t": "a"}


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.assignment_select as contract
    from src.ai.orchestration import select_assignments
    from src.dual_engine.computer import SidecarUnavailableError

    class _Down:
        def call(self, method, space_id, payload):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(RuntimeError, match="assignment select core unavailable"):
        select_assignments([_task("t1")], [{"id": "a", "job": "x"}])
