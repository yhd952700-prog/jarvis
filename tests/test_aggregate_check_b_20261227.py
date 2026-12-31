"""aggregate-check-b guard: employee aggregate residual shapes.

Probe-proven 2026-12-27: non-dict results/rows crashed
aggregate_results, container result/error/name rode (secret
included), string latency crashed, NaN/bool/negative latency
poisoned the average, a bare-string agents registry counted
characters, huge result text rode unbounded; pool KPI crashed
on tampered counts / bare-string employees and rode a
container pool name.
"""
import math

from src.ai.employee import AgentPool, Employee


def _employee():
    emp = object.__new__(Employee)
    emp.name = {"api_key": "SECRET"}
    emp.agents = {"a": object()}
    return emp


def test_garbage_results_and_rows_never_crash_or_count():
    emp = _employee()
    for garbage in ([{"status": "completed"}], "completed", None, 42):
        out = emp.aggregate_results(garbage)
        assert out["total_tasks"] == 0
        assert out["completed"] == 0
        assert out["success_rate"] == 0
    out = emp.aggregate_results({
        "t1": "completed",
        "t2": {"status": "completed", "result": "ok"},
        "t3": {"status": True, "result": "fake"},
    })
    assert out["total_tasks"] == 3
    assert out["completed"] == 1
    assert out["results"] == ["ok"]


def test_container_result_error_name_never_ride():
    emp = _employee()
    out = emp.aggregate_results({
        "t1": {"status": "completed",
               "result": {"api_key": "SECRET"}},
        "t2": {"status": "failed", "error": {"token": "SECRET"}},
        "t3": {"status": "failed", "error": "real error"},
    })
    assert "SECRET" not in repr(out)
    assert out["employee"] == ""
    assert out["results"] == [""]
    assert out["errors"] == ["real error"]


def test_latency_judged_finite_non_negative():
    emp = _employee()
    out = emp.aggregate_results({
        "t1": {"status": "completed", "latency_ms": "fast"},
        "t2": {"status": "completed", "latency_ms": float("nan")},
        "t3": {"status": "completed", "latency_ms": True},
        "t4": {"status": "completed", "latency_ms": -500},
        "t5": {"status": "completed", "latency_ms": 100},
    })
    assert math.isfinite(out["avg_latency_ms"])
    assert out["avg_latency_ms"] == 20.0


def test_agents_registry_and_result_text_bounded():
    emp = _employee()
    emp.agents = "abc"
    out = emp.aggregate_results({
        "t1": {"status": "completed", "result": "x" * 100000},
    })
    assert out["total_agents"] == 0
    assert len(out["results"][0]) <= 20000


def test_pool_kpi_tampered_never_crashes_or_rides():
    pool = object.__new__(AgentPool)
    pool.name = {"api_key": "SECRET"}

    class FakeEmp:
        def generate_kpi_report(self):
            return {"total_tasks_submitted": "3",
                    "completed_tasks": float("nan"),
                    "failed_tasks": -2}

    class GoodEmp:
        def generate_kpi_report(self):
            return {"total_tasks_submitted": 4,
                    "completed_tasks": 3, "failed_tasks": 1}

    pool.employees = {"alice": FakeEmp(), "bob": object(),
                      123: FakeEmp(), "carol": GoodEmp()}
    out = pool.aggregate_pool_kpi()
    assert "SECRET" not in repr(out)
    assert out["pool_name"] == ""
    assert out["total_tasks_submitted"] == 4
    assert out["total_completed"] == 3
    assert out["total_failed"] == 1
    assert out["overall_success_rate"] == 75.0
    assert set(out["employee_kpis"]) == {"alice", "carol"}

    pool.employees = "alice"
    out = pool.aggregate_pool_kpi()
    assert out["employee_count"] == 0
    assert out["overall_success_rate"] == 0
