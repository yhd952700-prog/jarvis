"""自我红队安检：只打自有权威，发现建修复任务，状态真接。"""

from __future__ import annotations

import os

import pytest

from src.security import redteam_selfcheck as rt


@pytest.fixture(autouse=True)
def _status_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_REDTEAM_STATUS_PATH",
                       str(tmp_path / "redteam-status.json"))


def test_all_checks_pass_on_real_authorities():
    status = rt.run_selfcheck(create_tasks=False)
    assert status["state"] == "ok", status
    assert status["checks_run"] == 4
    assert status["findings"] == 0
    assert rt.read_status()["state"] == "ok"


def test_never_run_is_honest():
    assert rt.read_status()["state"] == "never_run"


def test_finding_creates_fix_task_idempotently(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_TASK_LEDGER_DB",
                       str(tmp_path / "ledger.db"))
    broken = {"cross_space": lambda: [rt._finding("cross_space", "洞")]}
    first = rt.run_selfcheck(checks=broken)
    second = rt.run_selfcheck(checks=broken)
    assert first["state"] == "findings"
    assert first["tasks_created"] == 1
    assert second["tasks_created"] == 0
    from src.gateway.task_ledger import TaskLedger

    tasks = TaskLedger().list_tasks()["items"]
    titles = [t.get("title", "") for t in tasks]
    assert any("红队安检修复" in title for title in titles), titles


def test_check_error_not_reported_as_pass():
    def boom():
        raise RuntimeError("synthetic")

    status = rt.run_selfcheck(checks={"cross_space": boom},
                              create_tasks=False)
    assert status["state"] == "error"
    assert status["errors"] == ["cross_space"]


def test_status_endpoint_count_only():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from src.gateway.system_health import router

    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)
    body = client.get("/v1/system/redteam-status").json()
    assert body["state"] == "never_run"
    assert set(body) == {"state", "checks_run", "findings",
                         "finding_checks", "tasks_created", "errors",
                         "ran_at", "duration_seconds"}


def test_daily_job_registered_and_seeded(tmp_path):
    from datetime import datetime, timezone

    from src.tasks.local_scheduler import LocalScheduler
    from src.tasks.system_jobs import (
        REDTEAM_SELFCHECK_JOB, next_redteam_selfcheck_run,
        register_system_jobs, seed_system_jobs)

    nxt = next_redteam_selfcheck_run(
        datetime(2026, 12, 19, 5, 0, tzinfo=timezone.utc))
    assert (nxt.day, nxt.hour, nxt.minute) == (20, 4, 10)
    scheduler = LocalScheduler(db_path=str(tmp_path / "sched.db"))
    names = register_system_jobs(scheduler)
    assert REDTEAM_SELFCHECK_JOB in names
    ids = seed_system_jobs(scheduler)
    assert len(ids) == 3
    assert seed_system_jobs(scheduler) == ids  # 同日重复 seed 幂等
