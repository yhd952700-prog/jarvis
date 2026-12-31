"""调度器下一片：load_shed 查询面 + status 过滤 fail-closed。"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import scheduler_status
from src.tasks.local_scheduler import JOB_STATUSES, LocalScheduler


def _client(tmp_path):
    scheduler = LocalScheduler(
        str(tmp_path / "sched.db"),
        audit_sink=lambda action, outcome, details: None,
    )
    app = FastAPI()
    app.include_router(
        scheduler_status.build_router(viewer_dependency=lambda: object())
    )

    class _Host:
        def __init__(self, sched):
            self.scheduler = sched

    app.state.local_scheduler_host = _Host(scheduler)
    return scheduler, TestClient(app, raise_server_exceptions=False)


def test_stats_exposes_load_shed(tmp_path):
    scheduler, client = _client(tmp_path)
    try:
        stats = client.get("/v1/scheduler/stats")
        assert stats.status_code == 200, stats.text
        assert stats.json()["load_shed"] == {"shed_deferred": 0, "shedding": 0}
    finally:
        scheduler.close()


def test_jobs_invalid_status_422_not_silent_empty(tmp_path):
    scheduler, client = _client(tmp_path)
    try:
        scheduler.enqueue("smoke.job", delay_seconds=60)
        bad = client.get("/v1/scheduler/jobs", params={"status": "bogus"})
        assert bad.status_code == 422, bad.text
        assert bad.json()["detail"]["code"] == "invalid_job_status"
        for status in JOB_STATUSES:
            ok = client.get("/v1/scheduler/jobs", params={"status": status})
            assert ok.status_code == 200, (status, ok.text)
        pending = client.get(
            "/v1/scheduler/jobs", params={"status": "pending"}
        )
        assert len(pending.json()["jobs"]) == 1
    finally:
        scheduler.close()
