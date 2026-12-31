"""goal-check guards: goal/task shapes fail closed, never ride/crash."""
import json
import math

import pytest

from src.ai.goal_task_graph import (
    GoalDefinition, GoalStatus, GoalTaskGraph, GraphTaskStatus, TaskNode,
)


class _Provider:
    def generate_with_retry(self, prompt, temperature=0.3):
        return "[]"


def _graph(**kw):
    kw.setdefault("enable_observability", False)
    return GoalTaskGraph(provider=_Provider(), **kw)


def test_goal_definition_judged():
    with pytest.raises(ValueError):
        GoalDefinition(id={"api_key": "SECRET"}, description="d")
    with pytest.raises(ValueError):
        GoalDefinition(id="g", description={"x": "SECRET"})
    g = GoalDefinition(id="g", description="d", priority=["high"],
                       status="completed",
                       metadata={"api_key": "SECRET", "ok": 1},
                       created_at=float("nan"), updated_at="x")
    assert g.priority == "medium"
    assert g.status is GoalStatus.COMPLETED
    assert g.metadata == {"ok": 1}
    assert math.isfinite(g.created_at) and math.isfinite(g.updated_at)
    g2 = GoalDefinition(id="", description="d", status="bogus")
    assert g2.id.startswith("goal_") and g2.status is GoalStatus.PENDING


def test_task_node_judged():
    t = TaskNode(id="t1", description="d", task_type={"a": 1},
                 depends_on="task_0", status="ready",
                 assigned_agent={"x": 1}, error={"x": 1},
                 priority="high", metadata=[1], created_at=float("inf"))
    assert t.task_type == "general"
    assert t.depends_on == ["task_0"]
    assert t.status is GraphTaskStatus.READY
    assert t.assigned_agent is None and t.error is None
    assert t.priority == 0 and t.metadata == {}
    assert math.isfinite(t.created_at)
    assert TaskNode(id="t", description="d", priority=True).priority == 0
    assert TaskNode(id="t", description="d", priority=999).priority == 10
    with pytest.raises(ValueError):
        TaskNode(id={"x": 1}, description="d")


def test_observability_flag_and_decompose_shaping():
    g = _graph(enable_observability="false", max_tasks_per_goal=3)
    assert g.enable_observability is False and g._memory is None
    rows = [
        {"id": {"api_key": "SECRET"}, "description": "bad"},
        {"id": "t1", "description": "one", "type": ["a"],
         "depends_on": "t0", "priority": "high"},
        {"id": "t1", "description": "dup", "depends_on": [], "priority": 1},
        {"id": "t2", "description": {"x": 1}},
        {"id": "t3", "description": "three", "depends_on": [{"x": 1}, "t1"],
         "priority": 99},
        {"id": "t4", "description": "four"},
        {"id": "t5", "description": "five"},
    ]
    g._parse_decomposition_response = lambda response: rows
    tasks = g.decompose_goal(GoalDefinition(id="g1", description="do"))
    assert [t.id for t in tasks] == ["t1", "t3", "t4"]
    assert tasks[0].depends_on == ["t0"] and tasks[0].priority == 0
    assert tasks[1].depends_on == ["t1"] and tasks[1].priority == 10
    assert "SECRET" not in repr(tasks)


def test_decompose_error_no_secret_and_all_garbage_fallback():
    class Boom:
        def generate_with_retry(self, prompt, temperature=0.3):
            raise RuntimeError("key=SECRET123")
    g = GoalTaskGraph(provider=Boom(), enable_observability=False)
    with pytest.raises(RuntimeError) as exc:
        g.decompose_goal(GoalDefinition(id="g", description="x"))
    assert "SECRET123" not in str(exc.value)
    g2 = _graph()
    g2._parse_decomposition_response = lambda r: [{"id": {"x": 1}}]
    tasks = g2.decompose_goal(GoalDefinition(id="g2", description="x"))
    assert len(tasks) >= 3  # fallback, never empty fake success


def test_read_faces_tampered_no_crash():
    g = _graph()
    g.goal = GoalDefinition(id="g", description="d")
    t = TaskNode(id="t1", description="d")
    g.tasks = {"t1": t}
    g.goal_tasks["g"] = ["t1"]
    assert g.get_tasks_for_goal({"x": 1}) == []
    t.task_type = {"a": 1}
    t.status = "pending"
    t.depends_on = "t0"
    summary = g.get_graph_summary("g")
    assert summary["task_types"] == {"general": 1}
    assert summary["steps"][0]["status"] == "pending"
    assert summary["steps"][0]["depends_on"] == ["t0"]
    assert g.has_cycle([t, "garbage", None]) is False
    assert g.get_ready_tasks([t, {"x": 1}]) == []


def test_save_load_judged_no_secret_nan(tmp_path):
    g = _graph()
    g.goal = GoalDefinition(id="g", description="d",
                            metadata={"api_key": "SECRET", "n": float("nan")})
    g.tasks = {"t": TaskNode(id="t", description="d",
                             metadata={"password": "SECRET"},
                             result={"api_key": "SECRET", "ok": 2})}
    path = str(tmp_path / "s.json")
    g.save_state(path)
    text = open(path).read()
    assert "SECRET" not in text and "NaN" not in text
    # stock garbage rows: skip bad, clean good, never crash whole load
    data = {"goals": {"id": "g", "description": "d", "status": "bogus",
                      "metadata": {"api_key": "SECRET"}},
            "tasks": [
                {"id": {"x": 1}, "description": "bad"},
                "garbage",
                {"id": "t", "description": "d", "depends_on": "t0",
                 "status": "bogus", "priority": "high",
                 "metadata": {"api_key": "SECRET"},
                 "created_at": float("nan")},
            ]}
    open(path, "w").write(json.dumps(data))
    loaded = GoalTaskGraph.load_state(path, enable_observability=False,
                                      provider=_Provider())
    assert loaded.goal.status is GoalStatus.PENDING
    assert loaded.goal.metadata == {}
    assert list(loaded.tasks) == ["t"]
    task = loaded.tasks["t"]
    assert task.depends_on == ["t0"] and task.priority == 0
    assert task.metadata == {} and math.isfinite(task.created_at)


def test_agent_goal_shapes():
    from src.tasks.agent_goal import AgentGoalError, execute_agent_goal
    with pytest.raises(AgentGoalError):
        execute_agent_goal({"api_key": "SECRET"})
    with pytest.raises(AgentGoalError):
        execute_agent_goal("x" * 50000)

    class FakeGraph:
        goal = GoalDefinition(id="g", description="d")
        def decompose_goal(self):
            return [TaskNode(id="t", description="d")]
    # submit_to_queue="false" must not submit; garbage result shapes
    # from orchestrator are covered via monkeypatched run below.
    import src.ai.orchestration as orch
    orig = orch.TeamOrchestrator
    class FakeOrch:
        def __init__(self, graph, members, run, space_id=""):
            pass
        def run(self, goal_id):
            return {"status": {"x": 1}, "usage_total": {"tokens_in": "9"},
                    "completed": "2", "failed": None,
                    "synthesis": {"api_key": "SECRET"}}
    orch.TeamOrchestrator = FakeOrch
    try:
        out = execute_agent_goal("do it", bot_id={"x": 1},
                                 owner_account_id={"x": 1},
                                 runner=lambda *a, **k: "ok",
                                 graph=FakeGraph(),
                                 submit_to_queue="false")
    finally:
        orch.TeamOrchestrator = orig
    assert out["status"] == "failed"
    assert out["tokens_used"] == 0
    assert "SECRET" not in out["result_text"]
