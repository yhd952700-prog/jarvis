"""employee-check guards: residual shapes fail closed."""
from src.ai.employee import AgentPool, Employee, EmployeeTaskStatus


class _P:
    def generate_with_retry(self, prompt, **kw):
        return "ok"


def _emp():
    return Employee("alice", provider=_P(), agent_count=1,
                    enable_observability=False)


def test_execute_tasks_garbage_shapes():
    e = _emp(); tid = e.add_task("hi"); e.distribute_tasks()
    assert e.execute_tasks("task_0")[tid]["status"] == "completed"
    e = _emp(); tid = e.add_task("hi"); e.distribute_tasks()
    assert e.execute_tasks([["x"], tid, None])[tid]["status"] == "completed"
    for bad in ("5", float("nan"), float("inf"), -1, True, {"x": 1}):
        e = _emp(); tid = e.add_task("hi"); e.distribute_tasks()
        assert e.execute_tasks([tid], timeout_seconds=bad)[tid]["status"] == "completed", bad


def test_execute_result_secret_and_exception():
    e = _emp(); tid = e.add_task("hi"); e.distribute_tasks()
    aid = list(e.agents)[0]
    class Bad:
        id = aid
        def execute(self, task):
            return {"status": "completed",
                    "result": {"api_key": "SECRET123", "text": "done"}}
    e.agents[aid] = Bad()
    out = e.execute_tasks([tid])
    assert "SECRET123" not in repr(out) and "SECRET123" not in repr(e.tasks[tid].result)
    e = _emp(); tid = e.add_task("hi"); e.distribute_tasks(); aid = list(e.agents)[0]
    class Boom:
        id = aid
        def execute(self, task):
            raise RuntimeError("token=SECRET123")
    e.agents[aid] = Boom()
    out = e.execute_tasks([tid])
    assert "SECRET123" not in repr(out)
    assert out[tid]["error"] == "RuntimeError"


def test_distribute_tampered_and_bare_depends():
    e = _emp(); a = e.add_task("one")
    e.tasks[a].status = EmployeeTaskStatus.COMPLETED
    b = e.add_task("two"); e.tasks[b].depends_on = a
    assert e.distribute_tasks([b])
    e = _emp(); e.add_task("hi"); e.agents = {"x": object(), "y": "alice"}
    assert e.distribute_tasks() == {}
    e = _emp(); e.task_queue = "task_0"
    tid = e.add_task("hi")
    assert e.distribute_tasks([tid])


def test_goals_counters_and_task_collision():
    e = _emp(); e.goals = "goal-1"; e.total_goals_submitted = {"x": 1}
    e.record_goal_submitted("goal")
    assert e.goals == ["goal-1", "goal"] and e.total_goals_submitted == 1
    e.record_goal_finished("goal", "completed")
    e.record_goal_finished("goal", "completed")
    assert e.total_goals_completed == 1
    e = _emp(); a = e.add_task("one"); b = e.add_task("two")
    del e.tasks[a]; c = e.add_task("three")
    assert c not in (a, b) and e.tasks[b].description == "two" and len(e.tasks) == 2


def test_pool_and_probation_and_stable_id():
    pool = AgentPool("p"); pool.employees = "alice"
    assert pool.distribute_workload([{"description": "hi"}]) == {}
    pool = AgentPool("p"); pool.add_employee(_emp())
    class Boom:
        name = "boom"
        def run_workflow(self, tasks):
            raise RuntimeError("token=SECRET123")
    pool.employees["boom"] = Boom()
    out = pool.execute_parallel([{"description": "hi"}], timeout_seconds="x")
    assert "SECRET123" not in repr(out)
    prob = {"state": "probation", "nested": {"api_key": "S"}}
    e = Employee("bob", provider=_P(), agent_count=1,
                 enable_observability=False, probation=prob)
    prob["nested"]["api_key"] = "CHANGED"
    assert "CHANGED" not in repr(e.probation) and "api_key" not in repr(e.probation)
    e.employee_id = {"api_key": "S"}
    assert e.stable_id() == "bob"


def test_execute_counters_tampered():
    e = _emp(); tid = e.add_task("hi"); e.distribute_tasks()
    e.total_tasks_completed = "x"; e.completed_tasks = "done"
    out = e.execute_tasks([tid])
    assert out[tid]["status"] == "completed"
    assert e.total_tasks_completed == 1 and e.completed_tasks == [tid]
