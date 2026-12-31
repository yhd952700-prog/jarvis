"""kpi-check-b guard: KPI residual consistency/identity shapes.

Probe-proven 2026-12-28: submitted below terminal+pending+
running and agent_stats sums above totals rode the cleaned
row and the producer; assigned work counted nowhere; shadow
goal state/id double-counted or never finished, garbage/evil
state burned a submitted goal; pool row name disagreed with
its registry key and a namespace pool name rode; employee
stats echoed raw counters; stored garbage counters crashed
deserialize via int().
"""
import threading
import weakref
from types import SimpleNamespace as NS

from src.ai.employee import AgentPool, Employee
from src.common.aggregate_value import aggregate_kpi_row

TOK = "sk-" + "A" * 32


def test_clean_row_reconciles_pending_running_and_stats():
    row = aggregate_kpi_row({
        "employee_name": "alice", "total_tasks_submitted": 1,
        "completed_tasks": 1, "failed_tasks": 0,
        "pending_tasks": 5, "running_tasks": 3,
        "agent_stats": {
            "a1": {"agent_type": "coder", "completed": 50,
                   "failed": 0},
            "a2": {"agent_type": "coder", "completed": 0,
                   "failed": 50},
        },
    })
    assert row["completed_tasks"] == 50
    assert row["failed_tasks"] == 50
    assert row["success_rate"] == 50.0
    assert row["total_tasks_submitted"] == 108


def test_generate_reconciles_assigned_terminal_and_stats():
    emp = object.__new__(Employee)
    emp.name = "alice"
    emp.agent_types = ["coder"]
    emp.total_tasks_submitted = 0
    emp.total_tasks_completed = 0
    emp.total_tasks_failed = 0
    emp.agents = {"a1": NS(agent_type="coder", completed_tasks=4,
                           failed_tasks=1, total_latency_ms=50)}
    emp.tasks = {
        "t1": NS(status="pending"), "t2": NS(status="assigned"),
        "t3": NS(status="running"), "t4": NS(status="completed"),
        "t5": NS(status="failed"),
        "t6": NS(status="ｃｏｍｐｌｅｔｅｄ"),
    }
    out = emp.generate_kpi_report()
    assert out["pending_tasks"] == 2  # pending + assigned
    assert out["running_tasks"] == 1
    assert out["completed_tasks"] == 4  # agent stats sum wins
    assert out["failed_tasks"] == 1
    assert out["total_tasks_submitted"] == 8
    assert out["success_rate"] == 80.0


def _goal_emp():
    emp = object.__new__(Employee)
    emp.goals = []
    emp.total_goals_submitted = 0
    emp.total_goals_completed = 0
    emp.total_goals_failed = 0
    return emp


def test_goal_shadow_state_and_id_one_goal():
    emp = _goal_emp()
    emp.record_goal_finished("ｇ１", "ｃｏｍｐｌｅｔｅｄ")
    emp.record_goal_finished("g1", "completed")
    emp.record_goal_submitted("ｇ１")
    assert emp.goals == ["g1"]
    assert emp.total_goals_completed == 1
    assert emp.total_goals_submitted == 1


def test_goal_garbage_and_evil_state_never_burn():
    emp = _goal_emp()
    hooks = []

    class Evil(str):
        def __eq__(self, other):
            hooks.append("eq")
            return True

        __hash__ = str.__hash__

    emp.record_goal_finished("g2", "garbage-state")
    emp.record_goal_finished("g3", Evil("completed"))
    emp.record_goal_finished("g4", {"state": "completed"})
    assert hooks == []
    assert emp.goals == []
    assert emp.total_goals_submitted == 0
    assert emp.total_goals_completed == 0
    # a real finish afterwards still counts exactly once
    emp.record_goal_finished("g2", "cancelled")
    assert emp.total_goals_failed == 1
    assert emp.total_goals_submitted == 1


def test_pool_row_name_matches_registry_and_pool_identity():
    pool = object.__new__(AgentPool)
    pool.name = "agent:pool"
    fake = NS(generate_kpi_report=lambda: {
        "employee_name": TOK, "total_tasks_submitted": 10,
        "completed_tasks": 10, "failed_tasks": 0})
    pool.employees = {"alice": fake}
    out = pool.aggregate_pool_kpi()
    assert out["pool_name"] == ""
    # blank judged name falls back to the registry key
    assert out["employee_kpis"]["alice"]["employee_name"] == "alice"
    assert TOK not in repr(out)


def test_employee_stats_row_judged_and_reconciled():
    from src.common.report_value import clean_employee_stats_row

    out = clean_employee_stats_row({
        "name": TOK, "agent_count": "3",
        "total_tasks_submitted": 1, "total_tasks_completed": 50,
        "total_tasks_failed": 50, "total_goals_submitted": 1,
        "total_goals_completed": 3, "total_goals_failed": 1,
        "task_queue_length": -2,
    })
    assert out["name"] == ""
    assert out["agent_count"] == 0
    assert out["total_tasks_submitted"] == 100
    assert out["total_goals_submitted"] == 4
    assert out["task_queue_length"] == 0
    assert TOK not in repr(out)
    legit = clean_employee_stats_row({
        "name": "café ★", "agent_count": 2,
        "total_tasks_submitted": 9, "total_tasks_completed": 3,
        "total_tasks_failed": 1, "total_goals_submitted": 2,
        "total_goals_completed": 1, "total_goals_failed": 0,
        "task_queue_length": 4,
    })
    assert legit["name"] == "café ★"
    assert legit["agent_count"] == 2
    assert legit["total_tasks_submitted"] == 9
    assert legit["task_queue_length"] == 4


def test_store_deserialize_garbage_counters_never_crash():
    from src.ai.employee_store import EmployeeStore

    store = object.__new__(EmployeeStore)
    store._lock = threading.RLock()
    store._baselines = weakref.WeakKeyDictionary()
    emp = store._deserialize_employee({
        "name": "alice", "agent_count": 1,
        "agents": [{
            "id": "a1", "agent_type": "coder", "name": "a1",
            "status": "idle", "completed_tasks": "abc",
            "failed_tasks": True, "total_latency_ms": "inf",
        }],
        "tasks": [],
        "total_tasks_submitted": "abc",
        "total_tasks_completed": -5,
        "total_tasks_failed": 10 ** 30,
        "total_goals_submitted": 1.9,
        "total_goals_completed": True,
        "total_goals_failed": None,
        "goals": "g1",
    })
    assert emp.total_tasks_submitted == 0
    assert emp.total_tasks_completed == 0
    assert emp.total_tasks_failed == 10 ** 12
    assert emp.total_goals_submitted == 0
    assert emp.total_goals_completed == 0
    assert emp.total_goals_failed == 0
    agent = emp.agents["a1"]
    assert agent.completed_tasks == 0
    assert agent.failed_tasks == 0
    assert agent.total_latency_ms == 0
    assert emp.goals == ["g1"]
