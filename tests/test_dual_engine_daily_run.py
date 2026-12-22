"""daily run judgement sole authority is TS core (177A)."""
from __future__ import annotations

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from src.dual_engine import daily_run_judgement as contract
from src.tasks.local_handlers import (
    _daily_backup_job_key,
    _memory_sleep_job_key,
    _next_daily_run,
    _retention_job_key,
    next_daily_backup_run,
    next_daily_memory_sleep_run,
    next_daily_retention_run,
)
from src.tasks.reminder_time import next_local_hour_run, seed_daily_job

TZ = ZoneInfo("America/New_York")


def test_next_daily_run_before_and_at_target(monkeypatch):
    monkeypatch.setenv("TZ", "America/New_York")
    before = datetime(2026, 12, 22, 7, 59, 59, tzinfo=UTC)
    got = next_daily_backup_run(before)
    assert (got.hour, got.minute, got.day) == (3, 0, 22)
    at = datetime(2026, 12, 22, 8, 0, 0, tzinfo=UTC)
    got = next_daily_backup_run(at)
    assert (got.hour, got.minute, got.day) == (3, 0, 23)
    assert next_daily_retention_run(before).minute == 30
    assert next_daily_memory_sleep_run(before).minute == 45
    assert next_local_hour_run(9, before).hour == 9
    assert _next_daily_run(3, 0, before) == next_daily_backup_run(before)


def test_naive_now_is_utc(monkeypatch):
    monkeypatch.setenv("TZ", "America/New_York")
    naive = datetime(2026, 12, 22, 7, 0, 0)
    assert next_local_hour_run(9, naive) == next_local_hour_run(
        9, naive.replace(tzinfo=UTC))


def test_job_keys():
    run_at = datetime(2026, 1, 5, 3, 0, tzinfo=TZ)
    assert _daily_backup_job_key(run_at) == "jarvis.backup.daily:2026-01-05"
    assert _retention_job_key(run_at) == "jarvis.retention.daily:2026-01-05"
    assert _memory_sleep_job_key(run_at) == (
        "jarvis.memory.sleep.daily:2026-01-05")


def test_hour_minute_errors_preserved(monkeypatch):
    monkeypatch.setenv("TZ", "America/New_York")
    now = datetime(2026, 12, 22, 7, 0, tzinfo=UTC)
    with pytest.raises(ValueError, match="hour must be in 0..23"):
        _next_daily_run(24, 0, now)
    with pytest.raises(ValueError, match="minute must be in 0..59"):
        _next_daily_run(3, 60, now)
    with pytest.raises(TypeError, match="cannot be interpreted"):
        _next_daily_run(1.5, 0, now)
    with pytest.raises(OverflowError, match="greater than maximum"):
        _next_daily_run(2**31, 0, now)


def test_seed_daily_job_now_source():
    calls = []

    class Sched:
        def now(self):
            calls.append("now")
            return datetime(2026, 12, 22, 7, 0)

        def enqueue(self, job, run_at=None, job_key=None, payload=None):
            calls.append((job, run_at, job_key, payload))
            return 7

    def next_run(moment):
        calls.append(("next", moment))
        return datetime(2026, 12, 23, 3, 0)

    assert seed_daily_job(Sched(), "j", next_run, lambda r: "k:1") == 7
    assert calls[0] == "now"
    calls.clear()
    given = datetime(2026, 12, 22, 6, 0)
    assert seed_daily_job(Sched(), "j", next_run, lambda r: "k:1", given) == 7
    assert calls[0] == ("next", given)


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        next_daily_backup_run(datetime(2026, 12, 22, 7, 0,
                                       tzinfo=UTC))
