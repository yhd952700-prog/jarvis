"""kpi-check-d: cancelled tasks, submitted cap, rate cap,
garbage agent_stats, shadow duplicate agent_types."""
from types import SimpleNamespace as NS

from src.common.report_value import (
    clean_employee_stats_row, clean_kpi_report_row, report_rate)


def test_cancelled_tasks_count_failed_not_vanish():
    from src.ai.employee import Employee
    emp = Employee.__new__(Employee)
    emp.name = "alice"
    emp.agents = {}
    emp.agent_types = []
    emp.total_tasks_submitted = 0
    emp.total_tasks_completed = 0
    emp.total_tasks_failed = 0
    emp.tasks = {"t1": NS(status="cancelled"),
                 "t2": NS(status="cancelled"),
                 "t3": NS(status="completed")}
    row = emp.generate_kpi_report()
    assert row["failed_tasks"] == 2
    assert row["total_tasks_submitted"] == 3
    assert abs(row["success_rate"] - 100 / 3) < 1e-9


def test_submitted_never_below_parts_at_cap():
    row = clean_kpi_report_row({
        "employee_name": "a", "completed_tasks": 10 ** 13,
        "failed_tasks": 10 ** 13, "pending_tasks": 10 ** 13,
        "running_tasks": 10 ** 13})
    parts = (row["completed_tasks"] + row["failed_tasks"]
             + row["pending_tasks"] + row["running_tasks"])
    assert row["total_tasks_submitted"] >= parts
    stats = clean_employee_stats_row({
        "name": "a", "total_tasks_completed": 10 ** 13,
        "total_tasks_failed": 10 ** 13,
        "task_queue_length": 10 ** 13,
        "total_goals_completed": 10 ** 13,
        "total_goals_failed": 10 ** 13})
    assert stats["total_tasks_submitted"] >= (
        stats["total_tasks_completed"]
        + stats["total_tasks_failed"]
        + stats["task_queue_length"])
    assert stats["total_goals_submitted"] >= (
        stats["total_goals_completed"]
        + stats["total_goals_failed"])


def test_rate_not_distorted_by_count_cap():
    assert abs(report_rate(10 ** 13, 10 ** 12) - 1000 / 11) < 1e-9
    row = clean_kpi_report_row({
        "employee_name": "a", "completed_tasks": 10 ** 13,
        "failed_tasks": 10 ** 12})
    assert abs(row["success_rate"] - 1000 / 11) < 1e-9
    assert report_rate("garbage", 1) == 0
    assert report_rate(1, 0) == 100.0


def test_garbage_agent_stats_keeps_claimed_count():
    row = clean_kpi_report_row({
        "employee_name": "a", "agent_count": 5,
        "agent_stats": "garbage"})
    assert row["agent_count"] == 5
    row = clean_kpi_report_row({
        "employee_name": "a", "agent_count": 5,
        "agent_stats": {"x": {"agent_type": "coder",
                              "completed": 1, "failed": 0}}})
    assert row["agent_count"] == 1


def test_shadow_duplicate_agent_types_collapse():
    row = clean_kpi_report_row({
        "employee_name": "a", "agent_count": 1,
        "agent_types": ["Coder", "coder", "ＣＯＤＥＲ", "writer"]})
    assert row["agent_types"] == ["Coder", "writer"]
