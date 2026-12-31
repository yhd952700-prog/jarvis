"""Agent/employee residual guard (agent-check 20261227)."""
from unittest.mock import MagicMock

import pytest

import src.ai.employee as E


def mk(name="alice", **kw):
    kw.setdefault("enable_observability", False)
    kw.setdefault("provider", MagicMock())
    return E.Employee(name, **kw)


def test_employee_identity_shapes():
    with pytest.raises(ValueError):
        mk(name={"secret": "x"})
    e = mk(model={"secret": "k"}, owner_account_id={"x": 1},
           employee_id=["x"], role_description={"x": 1})
    assert e.model is None and e.owner_account_id == ""
    assert e.employee_id == "" and e.role_description == ""
    assert "secret" not in repr(e.__dict__)


def test_employee_agent_pool_shapes():
    assert mk(agent_count="3").agent_count == 3
    assert mk(agent_count=True).agent_count == 3
    assert mk(agent_count=0).agent_count == 1
    assert mk(agent_count=10 ** 6).agent_count <= 64
    e = mk(agent_types="general", default_capabilities="shell")
    assert e.agent_types == ["general"] * e.agent_count
    assert e.default_capabilities == ["shell"]


def test_employee_last_activity_shapes():
    e = mk(last_activity=[{"secret": 1}])
    assert e.last_activity == {}
    e.record_activity({"secret": "x"}, "completed", float("nan"))
    assert "secret" not in repr(e.last_activity)
    assert e.last_activity["at"] == e.last_activity["at"]  # not NaN


def test_employee_task_shapes():
    e = mk()
    tid = e.add_task({"secret": "x"}, priority="high", depends_on="task_9")
    task = e.tasks[tid]
    assert "secret" not in repr(task.__dict__)
    assert task.priority == 0 and task.depends_on == ["task_9"]
    assert e.add_tasks([{"description": "ok"}, "garbage", None]) != []
    assert e.distribute_tasks(["nope", {"x": 1}]) == {}


def test_employee_goal_accounting():
    e = mk()
    e.record_goal_finished("g1", "completed")
    e.record_goal_finished("g1", "completed")
    assert (e.total_goals_submitted, e.total_goals_completed) == (1, 1)
    e.record_goal_submitted({"secret": 1})
    assert e.total_goals_submitted == 1
    assert "secret" not in repr(e.goals)


def test_employee_normal_path():
    e = mk(agent_count=2, default_capabilities=["shell"], model="m1")
    assert len(e.agents) == 2 and e.model == "m1"
    tid = e.add_task("write report", priority=5)
    assert e.tasks[tid].priority == 5
    e.record_activity("did x", "completed", 123.0)
    assert e.current_status() == "completed"
