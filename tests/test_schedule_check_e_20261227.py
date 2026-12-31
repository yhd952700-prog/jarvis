"""schedule-check-e guard: system-job payload shapes + natural outcome.

Tampered stored payload (interval/slot/target_date) must not
crash the self-renewing chain or ride container/secret repr
into job_key; natural-schedule outcome must be exact shapes.
"""
import asyncio
from datetime import datetime, timezone

import pytest

from src.tasks import system_jobs as sj
from src.tasks.natural_schedule import (
    NaturalScheduleUnavailable,
    parse_natural_schedule,
)

SECRET = "sk-" + "a" * 24


class FakeSched:
    def __init__(self):
        self.enqueued = []

    def now(self):
        return datetime(2026, 12, 27, tzinfo=timezone.utc)

    async def enqueue_async(self, *args, **kwargs):
        self.enqueued.append((args, kwargs))
        return 1


def test_recovery_job_key_rejects_garbage():
    for bad in ({"x": SECRET}, True, 10 ** 30, SECRET, -1, 1.5, None):
        with pytest.raises(ValueError):
            sj.recovery_job_key(bad)
    assert sj.recovery_job_key(123) == "jarvis.system.recovery_scan:123"


def test_interval_garbage_fails_neutral_not_crash():
    for bad in (float("inf"), float("nan"), "300", 300.9, True,
                {"x": SECRET}, 10 ** 30, 1):
        with pytest.raises(ValueError):
            asyncio.run(sj.recovery_scan_local(
                FakeSched(), interval_seconds=bad))


def test_slot_garbage_chain_survives(monkeypatch):
    monkeypatch.setenv("AUDIT_DB_PATH", "/tmp/sched-e-guard-audit.db")

    async def fake_scan(**kwargs):
        return {"count": 0}

    monkeypatch.setattr(sj, "run_recovery_scan", fake_scan)
    sched = FakeSched()
    out = asyncio.run(sj.recovery_scan_local(
        sched, interval_seconds=300, slot={"x": SECRET}))
    assert out["next_run_at"]
    assert sched.enqueued
    key = sched.enqueued[0][1]["job_key"]
    assert SECRET not in key and "{" not in key


def test_target_date_garbage_chain_survives(monkeypatch):
    async def fake_audit(**kwargs):
        return {"counts": {}}

    monkeypatch.setattr(sj, "run_audit_reconciliation", fake_audit)
    sched = FakeSched()
    out = asyncio.run(sj.audit_reconciliation_local(
        sched, target_date={"x": SECRET}))
    assert out["next_run_at"]
    assert SECRET not in sched.enqueued[0][1]["job_key"]


def test_register_seed_garbage_scheduler():
    with pytest.raises((ValueError, TypeError)):
        sj.register_system_jobs(object())
    with pytest.raises((ValueError, TypeError)):
        sj.seed_system_jobs(object())


class _Client:
    def __init__(self, out):
        self.out = out

    def call(self, *args):
        return self.out


def test_natural_outcome_exact_shapes():
    class EvilDict(dict):
        def get(self, key, default=None):
            raise AssertionError("evil get hook ran")

    class EvilStr(str):
        pass

    for out in (
        EvilDict(cron="0 9 * * *", description="x"),
        {"cron": EvilStr("0 9 * * *"), "description": "x"},
        {"cron": "0 9 * * *", "description": SECRET},
        {"cron": SECRET, "description": "x"},
        {"cron": "0 9 * * *\nINJECT", "description": "x"},
        {"cron": "0 9 * * *", "description": "x\u202eabc"},
    ):
        with pytest.raises(NaturalScheduleUnavailable):
            parse_natural_schedule("每天9点", client=_Client(out))
    good = parse_natural_schedule(
        "每天9点",
        client=_Client({"cron": "0 9 * * *", "description": "每天9点"}))
    assert good == {"cron": "0 9 * * *", "description": "每天9点"}
