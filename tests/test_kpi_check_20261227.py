"""kpi-check guard: KPI residual shadow/invisible/consistency.

Probe-proven 2026-12-27: shadow count fields read 0, a fake
success_rate / 1e308 latency / unknown fields rode the pool KPI
row, split-secret and pure-punctuation names rode, a 1000-row
garbage prefix masked real fields, evil keys ran hash hooks;
generate_kpi_report rode agent_count/submitted inconsistency
and hid shadow pending/running; aggregate_results hid shadow
completed and rode split-secret/noncharacter text.
"""
import math
from types import SimpleNamespace as NS

from src.ai.employee import AgentPool, Employee, EmployeeTaskStatus
from src.common.aggregate_value import aggregate_kpi_row, aggregate_latency

TOK = "sk-" + "A" * 32
SPLIT = "sk-|" + "A" * 32


def test_kpi_row_shadow_fields_read_true_values():
    row = aggregate_kpi_row({
        "ｔｏｔａｌ_ｔａｓｋｓ_ｓｕｂｍｉｔｔｅｄ": 7,
        "completed_tasks": 3, "ｆａｉｌｅｄ_ｔａｓｋｓ": 1,
        "ｅｍｐｌｏｙｅｅ_ｎａｍｅ": "Alice",
    })
    assert row["total_tasks_submitted"] == 7
    assert row["completed_tasks"] == 3
    assert row["failed_tasks"] == 1
    assert row["employee_name"] == "Alice"
    assert row["success_rate"] == 75.0
    # exact + shadow conflict refuses the row
    assert aggregate_kpi_row({
        "completed_tasks": 3, "ｃｏｍｐｌｅｔｅｄ_ｔａｓｋｓ": 99,
    }) is None

    hooks = []

    class Evil(str):
        def __eq__(self, other):
            hooks.append("eq")
            return True

        def __hash__(self):
            hooks.append("hash")
            return 42

    row = {Evil("completed_tasks"): 5}
    hooks.clear()  # construction itself hashes; judgement must not
    assert aggregate_kpi_row(row) is None
    assert hooks == []


def test_kpi_row_fake_rate_unknown_and_secret_never_ride():
    row = aggregate_kpi_row({
        "employee_name": SPLIT, "completed_tasks": 0,
        "failed_tasks": 10, "success_rate": 100.0,
        "avg_latency_ms": 1e308, "note": SPLIT, "x": 1e308,
        "ｐａｓｓｗｏｒｄ": TOK, "pass word": TOK,
    })
    assert row["success_rate"] == 0
    assert row["employee_name"] == ""
    assert "note" not in row and "x" not in row
    assert "avg_latency_ms" not in row
    assert TOK not in repr(row) and SPLIT not in repr(row)
    assert aggregate_kpi_row({"employee_name": "!!!"})[
        "employee_name"] == ""
    # garbage prefix must not mask real fields
    big = {f"g{i}": i for i in range(1000)}
    big.update({"employee_name": "Alice", "completed_tasks": 2})
    row = aggregate_kpi_row(big)
    assert row["employee_name"] == "Alice"
    assert row["completed_tasks"] == 2
    assert "g0" not in row


def test_kpi_row_consistency_and_agent_stats():
    row = aggregate_kpi_row({
        "agent_count": 999, "total_tasks_submitted": 1,
        "completed_tasks": 50, "failed_tasks": 50,
        "pending_tasks": 2, "running_tasks": -0.0,
        "agent_stats": {
            "ａ１": {"agent_type": "general", "completed": 1,
                    "failed": 1, "success_rate": 100.0,
                    "avg_latency_ms": 1e308},
            "a1": {"agent_type": "shadow", "completed": 9,
                   "failed": 0},
            "!!!": {"completed": 5},
        },
    })
    # kpi-check-b: submitted also covers pending work
    assert row["total_tasks_submitted"] == 102
    assert row["success_rate"] == 50.0
    assert row["pending_tasks"] == 2
    assert row["running_tasks"] == 0
    assert list(row["agent_stats"]) == ["a1"]
    assert row["agent_count"] == 1
    stat = row["agent_stats"]["a1"]
    assert stat["success_rate"] == 50.0
    assert math.isfinite(stat["avg_latency_ms"])
    assert stat["avg_latency_ms"] <= 1e12


def _employee():
    emp = object.__new__(Employee)
    emp.name = "Alice"
    emp.agent_count = 999
    emp.agent_types = ["general"]
    emp.total_tasks_submitted = 1
    emp.total_tasks_completed = 50
    emp.total_tasks_failed = 50
    emp.agents = {"a1": NS(agent_type="general", completed_tasks=1,
                           failed_tasks=0, total_latency_ms=1e308)}
    emp.tasks = {
        "t1": NS(status="ｐｅｎｄｉｎｇ"),
        "t2": NS(status="pending​"),
        "t3": NS(status=EmployeeTaskStatus.PENDING),
        "t4": NS(status="running"),
        "t5": NS(status="ｒｕｎｎｉｎｇ"),
    }
    return emp


def test_generate_kpi_consistency_and_shadow_status():
    out = _employee().generate_kpi_report()
    assert out["agent_count"] == 1
    # kpi-check-b: submitted also covers pending/running
    assert out["total_tasks_submitted"] == 105
    assert out["pending_tasks"] == 3
    assert out["running_tasks"] == 2
    assert out["agent_stats"]["a1"]["avg_latency_ms"] <= 1e12


def test_aggregate_results_shadow_status_and_text():
    emp = object.__new__(Employee)
    emp.name = "Bob"
    emp.agents = {}
    out = emp.aggregate_results({
        "t1": {"status": "ｃｏｍｐｌｅｔｅｄ", "result": "done",
               "latency_ms": -0.0},
        "t2": {"ｓｔａｔｕｓ": "completed", "ｒｅｓｕｌｔ": SPLIT,
               "latency_ms": 10},
        "t3": {"status": "failed", "error": "x﷐y",
               "latency_ms": 10},
        "t4": {"status": "completed​", "result": TOK,
               "latency_ms": 10},
    })
    assert out["completed"] == 3
    assert out["failed"] == 1
    assert out["results"] == ["done", "", ""]
    assert out["errors"] == []
    assert repr(out["avg_latency_ms"]) != "-0.0"
    assert aggregate_latency(-0.0) == 0.0
    assert repr(aggregate_latency(-0.0)) == "0.0"


def test_pool_kpi_row_derived_and_legit_kept():
    pool = object.__new__(AgentPool)
    pool.name = "pool"
    fake = NS(generate_kpi_report=lambda: {
        "employee_name": "café ★", "total_tasks_submitted": 4,
        "completed_tasks": 3, "failed_tasks": 1,
        "success_rate": 0.0, "note": SPLIT})
    pool.employees = {"Eve": fake}
    out = pool.aggregate_pool_kpi()
    row = out["employee_kpis"]["Eve"]
    assert row["employee_name"] == "café ★"
    assert row["success_rate"] == 75.0
    assert "note" not in row
    assert out["overall_success_rate"] == 75.0
