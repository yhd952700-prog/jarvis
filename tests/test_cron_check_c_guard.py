"""cron-check-c: TickTrigger verdict backfill judged fail-closed."""
from __future__ import annotations

import asyncio

import pytest

import src.tasks.timing_trigger as tt


async def _cb():
    return None


def _mk(monkeypatch, verdict):
    monkeypatch.setattr(tt._contract, "judge", lambda m, p: verdict)
    return tt.TickTrigger(5, _cb, on_error=lambda e: None)


def test_tampered_interval_verdict_rejected(monkeypatch):
    for verdict in (
        {"action": "accept", "interval": -5},
        {"action": "accept", "interval": float("inf")},
        {"action": "bogus", "interval": 999},
        {"action": "accept", "interval": {"api_key": "SECRET"}},
        {"action": "accept", "interval": 5, "api_key": "SECRET"},
        {"action": "accept", "interval": 999},
        "garbage",
    ):
        with pytest.raises(Exception) as ei:
            _mk(monkeypatch, verdict)
        assert "SECRET" not in str(ei.value)


def test_interval_input_shape_and_callbacks(monkeypatch):
    monkeypatch.setattr(tt._contract, "judge",
                        lambda m, p: {"action": "raise_value"})
    with pytest.raises(Exception) as ei:
        tt.TickTrigger({"api_key": "SECRET"}, _cb,
                       on_error=lambda e: None)
    assert "SECRET" not in str(ei.value)
    monkeypatch.setattr(tt._contract, "judge",
                        lambda m, p: {"action": "accept", "interval": 5})
    with pytest.raises(TypeError):
        tt.TickTrigger(5, "notcallable", on_error=lambda e: None)
    with pytest.raises(TypeError):
        tt.TickTrigger(5, _cb, on_error=None)


def test_running_and_shutdown_verdicts(monkeypatch):
    trig = _mk(monkeypatch, {"action": "accept", "interval": 5})

    class Sched:
        running = False
        shut = False

        def shutdown(self, wait=False):
            self.shut = True

    sched = Sched()
    trig._scheduler = sched
    monkeypatch.setattr(tt._contract, "judge", lambda m, p: {"running": "false"})
    with pytest.raises(Exception):
        _ = trig.running
    monkeypatch.setattr(tt._contract, "judge", lambda m, p: {"action": "bogus"})
    with pytest.raises(Exception):
        trig.shutdown()
    assert trig._scheduler is sched and not sched.shut
    monkeypatch.setattr(tt._contract, "judge", lambda m, p: {"action": "shutdown"})
    trig.shutdown()
    assert sched.shut and trig._scheduler is None


def test_job_error_verdict_cannot_swallow(monkeypatch):
    seen = []
    trig = _mk(monkeypatch, {"action": "accept", "interval": 5})
    trig._on_error = seen.append

    class Ev:
        exception = RuntimeError("real failure")

    monkeypatch.setattr(tt._contract, "judge",
                        lambda m, p: {"action": "ignore_cancelled"})
    with pytest.raises(Exception):
        trig._job_error(Ev())
    assert seen == []

    class Ev2:
        exception = None

    monkeypatch.setattr(tt._contract, "judge", lambda m, p: {"action": "report"})
    with pytest.raises(Exception):
        trig._job_error(Ev2())
    assert seen == []


def test_status_verdict_reconciled(monkeypatch):
    trig = _mk(monkeypatch, {"action": "accept", "interval": 5})

    class Job:
        id = tt.TICK_JOB_ID

        class NR:
            def isoformat(self):
                return "2027-01-01T00:00:00+00:00"

        next_run_time = NR()

    class Sched:
        running = True

        def get_jobs(self):
            return [Job(), Job()]

    trig._scheduler = Sched()
    trig._version = {"api_key": "SECRET"}
    for verdict in (
        {"engine": {"api_key": "SECRET"}, "version_source": "version",
         "running": "false", "interval_seconds": float("nan"),
         "job_count": 999, "next_run_index": -1},
        {"engine": "apscheduler", "version_source": "empty",
         "running": True, "interval_seconds": 5.0, "job_count": 2,
         "next_run_index": 999},
        {"engine": "apscheduler", "version_source": "empty",
         "running": True, "interval_seconds": 5.0, "job_count": 2,
         "next_run_index": 0},
    ):
        monkeypatch.setattr(tt._contract, "judge", lambda m, p, v=verdict: v)
        with pytest.raises(Exception) as ei:
            trig.status()
        assert "SECRET" not in str(ei.value)
    # honest verdict; container version never rides
    monkeypatch.setattr(tt._contract, "judge", lambda m, p: {
        "engine": "apscheduler", "version_source": "version",
        "running": True, "interval_seconds": 5.0, "job_count": 2,
        "next_run_index": 1})
    status = trig.status()
    assert status["version"] == "" and status["job_count"] == 2
    assert status["next_run_time"] == "2027-01-01T00:00:00+00:00"


def test_start_plan_verdict_reconciled(monkeypatch):
    trig = _mk(monkeypatch, {"action": "accept", "interval": 5})
    trig._scheduler = object()
    monkeypatch.setattr(tt._contract, "judge", lambda m, p: {
        "action": "bogus", "job_defaults": {},
        "replace_existing": "false", "next_run": "later"})
    with pytest.raises(Exception):
        trig.start(asyncio.new_event_loop())
    assert trig._scheduler is not None
