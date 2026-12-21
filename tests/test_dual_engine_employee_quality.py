"""Employee quality judgement: TS sole authority (dual128 A).

The employee quality judgement of src/gateway/employees_ext.py
(status counts, terminal/in-progress split, completion/failure
rates, average completed duration with missing-timestamp count,
attempt total, last-task selection, manual rework counts,
availability and note selection) lives in
sidecar/src/employee-quality.ts; Python only reads the ledger
rows and extracts typed facts (status strings, numeric facts,
takeover parse/match booleans, retry count). Employee names,
task ids and detail_json bodies never cross IPC. Ledger
missing/query-failed fail-soft empty face stays Python and does
not call the core; core unavailable fails closed.
"""
from __future__ import annotations

import sqlite3

import pytest

from src.dual_engine import employee_quality as contract
from src.gateway import employees_ext

_ledger_counter = [0]


def _ledger(tmp_path, tasks, takeovers=(), retries=0):
    _ledger_counter[0] += 1
    path = tmp_path / f"jarvis_tasks_{_ledger_counter[0]}.sqlite"
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE tasks (task_id TEXT, status TEXT, started_at REAL,"
        " completed_at REAL, attempt_count INTEGER, human_hold INTEGER,"
        " created_at REAL, archived INTEGER, assignee_name TEXT,"
        " assignee_id TEXT)")
    conn.execute(
        "CREATE TABLE task_runs (task_id TEXT, detail_json TEXT,"
        " actor_id TEXT, event TEXT, actor_type TEXT)")
    for index, task in enumerate(tasks):
        conn.execute(
            "INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?,?)",
            (f"t{index}", task.get("status"), task.get("started_at"),
             task.get("completed_at"), task.get("attempt_count"),
             task.get("human_hold", 0), task.get("created_at"), 0,
             "Mia", "mia-1"))
    for index, detail in enumerate(takeovers):
        conn.execute(
            "INSERT INTO task_runs VALUES (?,?,?,?,?)",
            (f"x{index}", detail, "human-1", "takeover", "human"))
    for _ in range(retries):
        conn.execute(
            "INSERT INTO task_runs VALUES (?,?,?,?,?)",
            ("t0", "{}", "human-1", "retry_requested", "human"))
    conn.commit()
    conn.close()
    return str(path)


def _quality(monkeypatch, tmp_path, tasks, takeovers=(), retries=0):
    path = _ledger(tmp_path, tasks, takeovers, retries)
    monkeypatch.setattr(
        employees_ext, "_ledger_connection",
        lambda: _connect(path))
    return employees_ext._quality_for("Mia")


def _connect(path):
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=5.0)
    conn.row_factory = sqlite3.Row
    return conn


def test_contract_methods_and_envelope():
    assert "quality" in contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_quality_through_ts_core(monkeypatch, tmp_path):
    out = _quality(
        monkeypatch, tmp_path,
        [
            {"status": "completed", "started_at": 100.0,
             "completed_at": 160.0, "attempt_count": 2,
             "created_at": 1000.0},
            {"status": "completed", "started_at": None,
             "completed_at": 200.0, "attempt_count": 1,
             "created_at": 2000.0},
            {"status": "failed", "attempt_count": 3,
             "created_at": 1500.0},
            {"status": "running", "attempt_count": 0,
             "created_at": 500.0},
            {"status": None, "attempt_count": None,
             "created_at": None},
        ],
        takeovers=[
            '{"previous_assignee": {"name": " Mia ", "id": "z"}}',
            '{"previous_assignee": {"name": "Bob", "id": "bob"}}',
            "not json",
        ],
        retries=2,
    )
    assert out["available"] is True
    assert out["sample"] == 5
    assert list(out["status_counts"].items()) == [
        ("completed", 2), ("failed", 1), ("running", 1), ("", 1)]
    assert out["completed"] == 2
    assert out["failed"] == 1
    assert out["cancelled"] == 0
    assert out["terminal"] == 3
    assert out["in_progress"] == 2
    assert out["completion_rate"] == round(2 / 3, 4)
    assert out["failure_rate"] == round(1 / 3, 4)
    assert out["avg_duration_seconds"] == 60.0
    assert out["duration_sample"] == 1
    assert out["duration_missing"] == 1
    assert out["manual_retry_count"] == 2
    assert out["takeover_count"] == 1
    assert out["handed_off_count"] == 1
    assert out["manual_rework_count"] == 3
    assert out["auto_retry_attempts"] == 6
    assert out["last_task_at"] == "1970-01-01T00:33:20+00:00"
    assert len(out["notes"]) == 2


def test_quality_empty_and_handed_off_only(monkeypatch, tmp_path):
    out = _quality(monkeypatch, tmp_path, [])
    assert out["available"] is False
    assert out["sample"] == 0
    assert out["completion_rate"] is None
    assert out["avg_duration_seconds"] is None
    assert out["last_task_at"] is None
    assert out["notes"] == ["该员工还没有可统计的历史任务。"]
    out = _quality(
        monkeypatch, tmp_path, [],
        takeovers=['{"previous_assignee": {"id": "Mia"}}'])
    assert out["available"] is True
    assert out["handed_off_count"] == 1
    assert len(out["notes"]) == 2


def test_ledger_missing_fail_soft_without_core(monkeypatch):
    monkeypatch.setattr(employees_ext, "_ledger_connection", lambda: None)

    def _down(*args, **kwargs):
        raise AssertionError("core must not be called")

    monkeypatch.setattr(contract, "default_client", _down)
    out = employees_ext._quality_for("Mia")
    assert out["available"] is False
    assert out["notes"]


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    path = _ledger(tmp_path, [{"status": "completed"}])
    monkeypatch.setattr(
        employees_ext, "_ledger_connection", lambda: _connect(path))

    def _down(*args, **kwargs):
        raise contract.SidecarUnavailableError("core down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        employees_ext._quality_for("Mia")
