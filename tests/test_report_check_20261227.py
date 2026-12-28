"""Report-check guards: tampered KPI/SEO report state never crashes,
never rides containers/secrets, never fakes rates."""
import json

from src.ai.employee import Agent, Employee
from src.ai.seo_check import list_reports


def _employee():
    e = Employee.__new__(Employee)
    e.name = "x"; e.agent_count = 1; e.agent_types = ["general"]
    e.total_tasks_submitted = 2; e.total_tasks_completed = 1
    e.total_tasks_failed = 1
    a = Agent.__new__(Agent)
    a.agent_type = "general"; a.completed_tasks = 1; a.failed_tasks = 1
    a.total_latency_ms = 100.0; a.status = "idle"; a.current_task = None
    e.agents = {"a1": a}; e.tasks = {}
    return e, a


def test_kpi_report_ok():
    e, _ = _employee()
    r = e.generate_kpi_report()
    assert r["success_rate"] == 50.0
    assert r["agent_stats"]["a1"]["avg_latency_ms"] == 50.0


def test_kpi_garbage_counts_never_crash_or_fake():
    e, a = _employee()
    for bad in ("5", -3, float("nan"), float("inf"), True, {"s": 1}):
        e.total_tasks_completed = bad; e.total_tasks_failed = 1
        r = e.generate_kpi_report()
        # kpi-check-b: garbage counter reads 0, then totals
        # reconcile upward with the judged per-agent sum
        # (a1 completed 1) beside them -- never below it.
        assert r["completed_tasks"] == 1
        assert r["success_rate"] == 50.0
    a.completed_tasks = "2"
    r = e.generate_kpi_report()
    assert r["agent_stats"]["a1"]["completed"] == 0


def test_kpi_containers_never_ride():
    e, a = _employee()
    e.name = {"secret": "s3cr3t"}; a.agent_type = {"secret": "x"}
    e.agent_types = [{"secret": "y"}, "general", 5]
    a.total_latency_ms = float("inf")
    r = e.generate_kpi_report()
    assert "secret" not in json.dumps(r, default=str)
    assert r["agent_stats"]["a1"]["avg_latency_ms"] == 0


def test_kpi_garbage_registries_never_crash():
    e, _ = _employee()
    e.agents = "garbage"; e.tasks = {"t": object()}
    r = e.generate_kpi_report()
    assert r["agent_stats"] == {} and r["pending_tasks"] == 0
    e.agents = {("k",): object(), "a1": object()}
    r = e.generate_kpi_report()
    assert "secret" not in json.dumps(r, default=str)


def test_agent_status_garbage_never_crashes_or_rides():
    e, a = _employee()
    a.status = {"secret": "x"}; a.current_task = {"secret": "y"}
    a.completed_tasks = "3"
    out = e.get_agent_status()
    assert "secret" not in json.dumps(out, default=str)
    assert out["a1"]["completed"] == 0
    e.agents = "garbage"
    assert e.get_agent_status() == {}


def test_seo_list_reports_garbage_rows_cleaned(tmp_path):
    p = tmp_path / "seo.json"
    p.write_text(json.dumps({"reports": [
        {"id": "a", "space_id": "s1", "engine": "seo-structure-v1",
         "title": "T", "word_count": 10, "score": 88,
         "issues": [{"code": "x", "detail": "d"}]},
        {"id": "b", "space_id": "s1", "title": {"secret": "x"},
         "score": "high", "word_count": -1, "extra": {"k": "v"}},
        "garbage",
        {"space_id": "s2", "title": "other"},
        {"space_id": "s1"},
    ]}), encoding="utf-8")
    rows = list_reports(space_id="s1", path=p)
    assert rows[0]["score"] == 88 and rows[0]["title"] == "T"
    assert "secret" not in json.dumps(rows, default=str)
    assert all("extra" not in r for r in rows)
    assert rows[1]["score"] == 0 and rows[1]["word_count"] == 0
