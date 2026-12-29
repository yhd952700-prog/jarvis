"""dag-check-b guards: terminal/ready re-execution, shadow execute,
external ready rows, garbage-prefix scan, load recovery + duplicate
keys, goal-None/other-goal execution, summary status counts."""
import json

import pytest

from src.ai.goal_task_graph import (
    GoalDefinition, GoalStatus, GoalTaskGraph, GraphTaskStatus,
    PlannerStateError, TaskNode)
from src.common.goal_value import depends_on_list


def _graph(tasks, goal_id="g1"):
    graph = GoalTaskGraph(
        provider=object(),
        goal=GoalDefinition(id=goal_id, description="goal"),
        enable_observability=False)
    graph._store_tasks(goal_id, tasks)
    return graph


def test_rerun_completed_and_ready_then_execute():
    graph = _graph([
        TaskNode(id="a", description="a"),
        TaskNode(id="b", description="b", depends_on=["a"])])
    first = graph.execute_graph("g1", lambda aid, desc: {"ok": desc})
    assert first["status"] == "completed" and first["completed"] == 2
    calls = []
    second = graph.execute_graph(
        "g1", lambda aid, desc: calls.append(desc) or {"ok": desc})
    # Terminal work is never re-run nor failed by a re-execution.
    assert second["status"] == "completed"
    assert second["completed"] == 2 and second["failed"] == 0
    assert calls == []
    assert graph.tasks["a"].status is GraphTaskStatus.COMPLETED
    assert graph.tasks["b"].status is GraphTaskStatus.COMPLETED

    ready_graph = _graph([TaskNode(id="a", description="a")])
    assert [t.id for t in ready_graph.get_ready_tasks()] == ["a"]
    # Idempotent: a ready task is still ready, and still executable.
    assert [t.id for t in ready_graph.get_ready_tasks()] == ["a"]
    result = ready_graph.execute_graph("g1", lambda aid, desc: 1)
    assert result["status"] == "completed"
    assert ready_graph.tasks["a"].status is GraphTaskStatus.COMPLETED


def test_shadow_execute_task_and_external_ready_rows():
    graph = _graph([TaskNode(id="Alice", description="a")])
    result = graph.execute_task("ALICE", lambda aid, desc: 1)
    assert result["status"] == "completed"
    assert result["task_id"] == "Alice"
    assert graph.tasks["Alice"].status is GraphTaskStatus.COMPLETED
    assert "Alice" in graph.completed_tasks

    external = [
        TaskNode(id="p", description="p",
                 status=GraphTaskStatus.COMPLETED),
        TaskNode(id="q", description="q", depends_on=["P"])]
    assert [t.id for t in graph.get_ready_tasks(external)] == ["q"]


def test_garbage_prefix_never_hides_real_rows(tmp_path):
    graph = _graph([TaskNode(id="x", description="x")])
    rows = [object()] * 10000 + [TaskNode(id="real", description="r")]
    assert [t.id for t in graph.get_execution_order(rows)] == ["real"]
    assert depends_on_list([object()] * 800 + ["alice"]) == ["alice"]

    path = tmp_path / "state.json"
    path.write_text(json.dumps({
        "goals": {"id": "g1", "description": "goal"},
        "tasks": [123] * 10000 + [{"id": "real", "description": "r"}]}))
    loaded = GoalTaskGraph.load_state(
        str(path), provider=object(), enable_observability=False)
    assert list(loaded.tasks) == ["real"]


def test_load_recovers_running_ready_and_rejects_duplicate_keys(tmp_path):
    path = tmp_path / "state.json"
    path.write_text(json.dumps({
        "version": 1,
        "goals": {"id": "g1", "description": "goal",
                  "status": "executing"},
        "tasks": [
            {"id": "a", "description": "a", "status": "running"},
            {"id": "b", "description": "b", "status": "ready",
             "depends_on": ["a"]}]}))
    loaded = GoalTaskGraph.load_state(
        str(path), provider=object(), enable_observability=False)
    # A crashed run recovers as work to do, never blocked-failed.
    assert loaded.goal.status is GoalStatus.DECOMPOSED
    assert loaded.tasks["a"].status is GraphTaskStatus.PENDING
    assert loaded.tasks["b"].status is GraphTaskStatus.PENDING
    result = loaded.execute_graph("g1", lambda aid, desc: 1)
    assert result["status"] == "completed" and result["completed"] == 2

    dup = tmp_path / "dup.json"
    dup.write_text(
        '{"goals":{"id":"g1","description":"goal"},'
        '"tasks":[{"id":"a","description":"a","status":"completed"}],'
        '"tasks":[{"id":"b","description":"b","status":"pending"}]}')
    with pytest.raises(PlannerStateError):
        GoalTaskGraph.load_state(
            str(dup), provider=object(), enable_observability=False)
    # Save merging over a duplicate-key disk state refuses, file intact.
    before = dup.read_text()
    graph = _graph([TaskNode(id="a", description="a")])
    with pytest.raises(PlannerStateError):
        graph.save_state(str(dup))
    assert dup.read_text() == before


def test_execute_other_goal_never_stamps_or_crashes():
    graph = _graph([TaskNode(id="a", description="a",
                             status=GraphTaskStatus.COMPLETED)])
    graph._store_tasks("g2", [TaskNode(id="c", description="c")])
    result = graph.execute_graph("g2", lambda aid, desc: 1)
    assert result["status"] == "completed"
    assert result["goal_id"] == "g2"
    # The resident goal is a different goal: never stamped executing/
    # completed by another goal's run, its completion set survives.
    assert graph.goal.status is GoalStatus.PENDING
    assert "a" in graph.completed_tasks
    assert graph.get_graph_summary("g1")["completed"] == 1

    graph.goal = None
    graph._store_tasks("g3", [TaskNode(id="d", description="d")])
    result = graph.execute_graph("g3", lambda aid, desc: 1)
    assert result["status"] == "completed" and result["completed"] == 1


def test_summary_counts_status_not_shadow_sets():
    graph = _graph([
        TaskNode(id="Alice", description="a",
                 status=GraphTaskStatus.COMPLETED),
        TaskNode(id="bob", description="b",
                 status=GraphTaskStatus.FAILED),
        TaskNode(id="cid", description="c",
                 status=GraphTaskStatus.SKIPPED)])
    graph.completed_tasks.clear()
    graph.completed_tasks.add("ALICE")
    graph.failed_tasks.clear()
    summary = graph.get_graph_summary("g1")
    assert summary["completed"] == 1
    assert summary["failed"] == 1
    assert summary["skipped"] == 1
    assert summary["pending"] == 0
