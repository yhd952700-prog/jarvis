"""tick trigger judgement sole authority is TS core (175A)."""
from __future__ import annotations

import asyncio

import pytest

from src.dual_engine import tick_trigger_judgement as contract
from src.tasks.timing_trigger import TICK_JOB_ID, TickTrigger


async def _cb():
    return None


def test_interval_judgement_by_ts_core():
    trig = TickTrigger(2.5, _cb, on_error=lambda exc: None)
    assert trig.interval_seconds == 2.5
    for bad in (0, -1, float("nan"), float("inf"), "x", None):
        with pytest.raises((ValueError, TypeError)):
            TickTrigger(bad, _cb, on_error=lambda exc: None)


def test_status_and_shutdown_shape():
    trig = TickTrigger(5, _cb, on_error=lambda exc: None)
    assert trig.running is False
    status = trig.status()
    assert status == {
        "engine": "apscheduler",
        "version": "",
        "running": False,
        "interval_seconds": 5.0,
        "job_count": 0,
        "next_run_time": None,
    }
    trig.shutdown()  # noop, no scheduler
    assert TICK_JOB_ID == "jarvis.local_scheduler.tick"


def test_job_error_classification():
    seen = []
    trig = TickTrigger(5, _cb, on_error=seen.append)

    class Event:
        exception = asyncio.CancelledError()

    trig._job_error(Event())
    assert seen == []

    class Event2:
        exception = RuntimeError("boom")

    trig._job_error(Event2())
    assert len(seen) == 1
    assert str(seen[0]) == "boom"

    class Event3:
        exception = None

    trig._job_error(Event3())
    assert len(seen) == 2
    assert "without exception detail" in str(seen[1])


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        TickTrigger(5, _cb, on_error=lambda exc: None)
