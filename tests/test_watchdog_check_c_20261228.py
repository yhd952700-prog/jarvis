"""watchdog-check-c guards: residual watchdog surfaces.

watchdog first batch / watch a-c / pressure judged surfaces not
redone. Residual: local scheduler poll audit exception-text echo
(task_residual registered residual + daily_backup deferred /
retention / memory_sleep siblings, dispatch watchdog precedent is
type-name only) and bot patrol estop_fn raising / non-callable
crashing the whole patrol round (doc: never throws to scheduler;
unreadable estop must fail closed, never blind-restart).
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import pytest

SECRET = "sk-live-SECRETVALUE123456"


class _Sched:
    owner = "test-owner"

    def __init__(self):
        self.audits = []
        self.enqueued = []

    def audit_event(self, action, outcome, details):
        self.audits.append((action, outcome, details))

    def now(self):
        return datetime(2026, 12, 28, tzinfo=timezone.utc)

    async def enqueue_async(self, job, run_at=None, job_key=None,
                            payload=None):
        self.enqueued.append((job, job_key, payload))


def _blob(sched):
    return repr(sched.audits)


def test_task_residual_audit_no_exception_text(monkeypatch):
    import src.tasks.local_handlers as lh
    import src.tasks.task_residual_job as trj

    def boom(scheduler_db=None):
        raise RuntimeError(f"db failed {SECRET}")

    monkeypatch.setattr(trj, "produce_residual_evidence", boom)
    sched = _Sched()
    sched.db_path = ":memory:"
    with pytest.raises(RuntimeError):
        asyncio.run(lh.task_residual_poll(sched, interval_seconds=3600))
    assert SECRET not in _blob(sched)
    assert sched.audits[0][2]["error"] == "RuntimeError"


def test_retention_audit_no_exception_text(monkeypatch):
    import src.tasks.local_handlers as lh

    monkeypatch.setattr(lh, "retention_settings",
                        lambda: {"enabled": True})

    def boom(*a, **k):
        raise RuntimeError(f"prune failed {SECRET}")

    monkeypatch.setattr(lh, "prune_all", boom)
    sched = _Sched()
    with pytest.raises(RuntimeError):
        asyncio.run(lh.retention_daily(sched))
    assert SECRET not in _blob(sched)
    errors = [d for _, o, d in sched.audits if o == "error"]
    assert errors and errors[0]["error"] == "RuntimeError"


def test_memory_sleep_audit_no_exception_text(monkeypatch):
    import src.tasks.local_handlers as lh

    def boom():
        raise RuntimeError(f"sleep failed {SECRET}")

    monkeypatch.setattr(lh, "run_memory_sleep_all_spaces", boom)
    sched = _Sched()
    with pytest.raises(RuntimeError):
        asyncio.run(lh.memory_sleep_daily(sched))
    assert SECRET not in _blob(sched)
    errors = [d for _, o, d in sched.audits if o == "error"]
    assert errors and errors[0]["error"] == "RuntimeError"


def test_daily_backup_deferred_audit_no_exception_text(monkeypatch):
    import src.tasks.local_handlers as lh

    def boom(_dir):
        raise lh.AutoBackupDeferred(f"deferred {SECRET}")

    monkeypatch.setattr(lh, "run_daily_auto_backup", boom)
    sched = _Sched()
    result = asyncio.run(lh.daily_backup(sched))
    assert result["status"] == "deferred"
    assert SECRET not in _blob(sched)
    deferred = [d for _, o, d in sched.audits if o == "deferred"]
    assert deferred and deferred[0]["reason"] == "AutoBackupDeferred"


def _patrol(tmp_path, estop_fn):
    from src.ai.bot_patrol import run_patrol_once

    return asyncio.run(run_patrol_once(
        pumps={}, queue=object(), estop_fn=estop_fn,
        restarter=lambda p: None,
        notifier=lambda *a, **k: {},
        anomaly_notifier=lambda *a, **k: {},
        probation_lookup=lambda b: "promoted",
        state_path=tmp_path / "patrol_state.json",
        goals=[],
        radar_scan=lambda **k: {},
        rss_poll=lambda **k: {},
        external_poll=lambda **k: {},
        contract_poll=lambda: {},
    ))


def test_patrol_estop_raising_fails_closed_not_crash(tmp_path):
    def boom():
        raise RuntimeError(f"estop unreadable {SECRET}")

    report = _patrol(tmp_path, boom)
    assert report["estop_active"] is True
    assert report["bots"] == []
    assert SECRET not in repr(report)


def test_patrol_estop_non_callable_fails_closed(tmp_path):
    report = _patrol(tmp_path, "not-callable")
    assert report["estop_active"] is True


def test_patrol_estop_false_still_open(tmp_path):
    report = _patrol(tmp_path, lambda: False)
    assert report["estop_active"] is False
