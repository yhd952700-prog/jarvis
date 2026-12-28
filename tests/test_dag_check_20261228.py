"""dag-check guards: shadow DAG identity, external order rows,
re-store orphans/stale completion, terminal rollback by shadow
spelling, load duplicates, evil containers, bounded store."""
import json

from src.ai.goal_task_graph import (
    GoalDefinition, GoalTaskGraph, GraphTaskStatus, TaskNode)
from src.common.goal_value import dag_canonical_id, dag_identity_key


def _graph(tasks, goal_id="g1"):
    graph = GoalTaskGraph(
        provider=object(),
        goal=GoalDefinition(id=goal_id, description="goal"),
        enable_observability=False)
    graph._store_tasks(goal_id, tasks)
    return graph


def test_shadow_dep_resolves_to_stored_node():
    graph = _graph([
        TaskNode(id="bob", description="b", depends_on=["ALICE"]),
        TaskNode(id="Alice", description="a")])
    assert [t.id for t in graph.get_execution_order()] == ["Alice", "bob"]
    assert graph.has_cycle() is False
    assert [t.id for t in graph.get_ready_tasks()] == ["Alice"]
    graph.completed_tasks.add("Alice")
    graph.tasks["Alice"].status = GraphTaskStatus.COMPLETED
    assert graph._is_ready("bob") is True
    assert dag_identity_key("Ａｌｉｃｅ") == dag_identity_key("alice")
    assert dag_canonical_id("ALICE", ["Alice", "bob"]) == "Alice"
    assert dag_canonical_id("mallory", ["Alice"]) is None


def test_shadow_duplicates_first_win_and_goal_shadow_lookup():
    graph = _graph([
        TaskNode(id="Alice", description="a"),
        TaskNode(id="ALICE", description="a2"),
        TaskNode(id="Ａｌｉｃｅ", description="a3")])
    assert list(graph.tasks) == ["Alice"]
    assert [t.id for t in graph.get_tasks_for_goal("G1")] == ["Alice"]
    assert [t.id for t in graph.get_tasks_for_goal("ｇ1")] == ["Alice"]


def test_external_rows_order_not_vanish():
    graph = _graph([TaskNode(id="x", description="x")])
    ext = [TaskNode(id="q", description="q", depends_on=["P"]),
           TaskNode(id="p", description="p")]
    assert [t.id for t in graph.get_execution_order(ext)] == ["p", "q"]
    assert graph.has_cycle(ext) is False
    cyclic = [TaskNode(id="a", description="a", depends_on=["B"]),
              TaskNode(id="b", description="b", depends_on=["a"])]
    assert graph.has_cycle(cyclic) is True


def test_restore_drops_orphans_edges_and_stale_completion():
    graph = _graph([
        TaskNode(id="a", description="a",
                 status=GraphTaskStatus.COMPLETED),
        TaskNode(id="b", description="b", depends_on=["a"])])
    graph.completed_tasks.add("a")
    graph._store_tasks("g1", [
        TaskNode(id="a", description="a2"),
        TaskNode(id="b", description="b", depends_on=["a"])])
    assert graph.completed_tasks == set()
    assert [t.id for t in graph.get_ready_tasks()] == ["a"]
    graph._store_tasks("g1", [TaskNode(id="b", description="b2")])
    assert list(graph.tasks) == ["b"]
    assert dict(graph.task_dependencies) == {}
    assert [t.id for t in graph.get_execution_order()] == ["b"]


def test_cross_goal_completed_dep_and_execute():
    graph = _graph([TaskNode(
        id="a", description="a", status=GraphTaskStatus.COMPLETED)])
    graph._store_tasks("g2", [
        TaskNode(id="b", description="b", depends_on=["A"])])
    graph.goal = GoalDefinition(id="g2", description="goal2")
    result = graph.execute_graph("G2", lambda aid, desc: {"ok": 1})
    assert result["status"] == "completed"
    assert result["completed"] == 1


def test_merge_shadow_spelling_no_terminal_rollback():
    merged = GoalTaskGraph._merge_state_documents(
        {"goals": {"id": "G1", "status": "completed"},
         "tasks": [{"id": "Alice", "status": "completed"}]},
        {"goals": {"id": "g1", "status": "pending"},
         "tasks": [{"id": "ALICE", "status": "pending"}]})
    assert merged["goals"]["status"] == "completed"
    assert merged["tasks"] == [{"id": "Alice", "status": "completed"}]


def test_load_shadow_duplicates_first_win(tmp_path):
    path = tmp_path / "state.json"
    path.write_text(json.dumps({
        "goals": {"id": "g1", "description": "goal"},
        "tasks": [
            {"id": "Alice", "description": "a", "status": "completed"},
            {"id": "ALICE", "description": "a2", "status": "pending"},
            {"id": "Alice", "description": "a3", "status": "pending"},
            {"id": "bob", "description": "b", "depends_on": ["ALICE"]},
        ]}), encoding="utf-8")
    graph = GoalTaskGraph.load_state(
        str(path), provider=object(), enable_observability=False)
    assert list(graph.tasks) == ["Alice", "bob"]
    assert graph.goal_tasks["g1"] == ["Alice", "bob"]
    assert graph.tasks["Alice"].status == GraphTaskStatus.COMPLETED
    assert graph.tasks["bob"].depends_on == ["Alice"]
    assert [t.id for t in graph.get_ready_tasks()] == ["bob"]


def test_evil_containers_and_bounded_store():
    class EvilList(list):
        def __iter__(self):
            raise AssertionError("evil iter ran")

    class EvilTask(TaskNode):
        def __post_init__(self):
            raise AssertionError("evil post_init ran")

    graph = _graph([TaskNode(id="a", description="a")])
    assert graph.get_execution_order(EvilList()) == []
    evil = object.__new__(EvilTask)
    evil.id, evil.description = "e", "e"
    graph._store_tasks("g1", [evil])
    assert "e" not in graph.tasks
    many = [TaskNode(id=f"t{i}", description="x")
            for i in range(10050)]
    graph._store_tasks("g1", many)
    assert len(graph.tasks) == 10000
