"""kpi-check-c guard: KPI residual consistency/identity shapes.

Probe-proven 2026-12-28: fleet bots section echoed raw
str()/int() identity and counters (container name repr,
string/bool/negative/huge counts, submitted below terminal,
garbage count crashed the whole section, shadow duplicate
bots double-counted); per-agent avg latency rode beside
zero work; case-shadow agent ids (a/A) double-counted in
the cleaned row and the producer; employee stats submitted
below completed+failed+queued rode; roster stats row counted
raw registry/queue lengths (garbage/duplicate/shadow rows);
pool KPI dropped pending/running totals beside a submitted
total that includes them.
"""
import sys
import types
from types import SimpleNamespace as NS

from src.ai.employee import AgentPool, Employee
from src.common.report_value import (
    clean_employee_stats_row, clean_kpi_report_row)

TOK = "sk-" + "A" * 32


def test_clean_row_latency_no_work_and_case_shadow_agent():
    row = clean_kpi_report_row({"agent_stats": {
        "a": {"agent_type": "coder", "completed": 0,
              "failed": 0, "avg_latency_ms": 999},
        "A": {"agent_type": "coder", "completed": 5,
              "failed": 0, "avg_latency_ms": 10},
        "b": {"agent_type": "coder", "completed": 1,
              "failed": 1, "avg_latency_ms": 20},
    }})
    assert row["agent_count"] == 2
    assert row["completed_tasks"] == 1
    assert row["agent_stats"]["a"]["avg_latency_ms"] == 0
    assert row["agent_stats"]["b"]["avg_latency_ms"] == 20
    # types beside stats never read empty
    assert row["agent_types"] == ["coder"]


def test_employee_stats_submitted_covers_queue():
    row = clean_employee_stats_row({
        "name": "alice", "total_tasks_submitted": 1,
        "total_tasks_completed": 1, "total_tasks_failed": 1,
        "task_queue_length": 5})
    assert row["total_tasks_submitted"] == 7


def test_producer_case_shadow_agent_one():
    emp = object.__new__(Employee)
    emp.name = "alice"
    emp.agent_types = ["coder"]
    emp.total_tasks_submitted = 0
    emp.total_tasks_completed = 0
    emp.total_tasks_failed = 0
    agent = NS(agent_type="coder", completed_tasks=1,
               failed_tasks=0, total_latency_ms=10)
    emp.agents = {"a": agent, "A": agent, "b": agent}
    emp.tasks = {}
    out = emp.generate_kpi_report()
    assert out["agent_count"] == 2
    assert out["completed_tasks"] == 2
    assert out["total_tasks_submitted"] == 2


def test_pool_pending_running_totals():
    pool = object.__new__(AgentPool)
    pool.name = "pool"
    fake = NS(generate_kpi_report=lambda: {
        "employee_name": "alice", "total_tasks_submitted": 10,
        "completed_tasks": 1, "failed_tasks": 1,
        "pending_tasks": 5, "running_tasks": 3,
        "agent_stats": {}})
    pool.employees = {"alice": fake, "ALICE": fake}
    out = pool.aggregate_pool_kpi()
    assert out["employee_count"] == 1
    assert out["total_pending_tasks"] == 5
    assert out["total_running_tasks"] == 3
    assert out["total_tasks_submitted"] == 10


def test_fleet_bots_judged_counts_identity():
    import src.ai.fleet_status as fs
    fake = types.ModuleType("src.ai.probation")
    fake.probation_state = lambda row: {
        "state": "promoted", "level": 1, "approved_streak": 0,
        "required_streak": 1, "pending_approvals": 0}
    old = sys.modules.get("src.ai.probation")
    sys.modules["src.ai.probation"] = fake
    try:
        class Store:
            def export_employees(self):
                return [
                    {"name": {"api_key": TOK},
                     "employee_id": ["x"],
                     "owner_account_id": {"a": 1},
                     "total_tasks_submitted": "7",
                     "total_tasks_completed": True,
                     "total_tasks_failed": -3},
                    {"name": "alice", "employee_id": "alice",
                     "total_tasks_submitted": 1,
                     "total_tasks_completed": 5,
                     "total_tasks_failed": 5},
                    {"name": "ALICE", "employee_id": "ALICE",
                     "total_tasks_submitted": 99,
                     "total_tasks_completed": 99,
                     "total_tasks_failed": 0},
                    {"name": "bob", "employee_id": "bob",
                     "total_tasks_submitted": 1.9,
                     "total_tasks_completed": 10 ** 20,
                     "total_tasks_failed": 0},
                    {"name": "carol", "employee_id": "carol",
                     "total_tasks_submitted": "garbage"},
                ]
        bots = fs._bots_section(Store())["bots"]
    finally:
        if old is None:
            sys.modules.pop("src.ai.probation", None)
        else:
            sys.modules["src.ai.probation"] = old
    assert TOK not in repr(bots)
    names = [b["name"] for b in bots]
    assert names.count("alice") == 1
    alice = bots[names.index("alice")]
    assert alice["total_tasks_submitted"] == 10
    bob = bots[names.index("bob")]
    assert bob["total_tasks_completed"] == 10 ** 12
    assert bob["total_tasks_submitted"] == 10 ** 12
    carol = bots[names.index("carol")]
    assert carol["total_tasks_submitted"] == 0
    for bot in bots:
        assert type(bot["name"]) is str
        assert "{" not in bot["name"]
        assert bot["total_tasks_failed"] >= 0


def test_roster_stats_row_judged_lengths():
    from src.gateway.ai_management import AIStateManager
    emp = NS(
        name="alice",
        agents={"a": object(), "A": object(),
                "agent:a": object(), "": object()},
        task_queue=["t1", "t1", "", None, {"x": 1}],
        total_tasks_submitted=0, total_tasks_completed=0,
        total_tasks_failed=0, total_goals_submitted=0,
        total_goals_completed=0, total_goals_failed=0)
    row = AIStateManager._employee_stats_row(emp)
    assert row["agent_count"] == 1
    assert row["task_queue_length"] == 1
    assert row["total_tasks_submitted"] == 1
