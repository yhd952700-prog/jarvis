"""interval chain judgement sole authority is TS core (176A)."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from src.dual_engine import interval_chain_judgement as contract
from src.tasks.local_handlers import (
    _interval_chain_eligible,
    _next_interval_slot,
    heartbeat_job_key,
    heartbeat_slot,
    heartbeat_slot_start,
    interval_job_key,
    interval_slot,
    interval_slot_start,
)

NOW = datetime(2026, 12, 22, 8, 0, 0)


def test_slot_and_key_judgement_by_ts_core():
    slot = interval_slot(NOW, 300.0)
    assert slot == int(NOW.replace(tzinfo=UTC).timestamp() // 300.0)
    assert heartbeat_slot(NOW, 300.0) == slot
    assert interval_job_key("jarvis.local.heartbeat", 300.0, slot) == (
        f"jarvis.local.heartbeat:300:{slot}"
    )
    assert heartbeat_job_key(33.3, 7) == "jarvis.local.heartbeat:33.3:7"
    assert interval_slot_start(1000, 33.3) == datetime.fromtimestamp(
        33300.0, tz=UTC
    ).replace(tzinfo=None)
    assert heartbeat_slot_start(1000, 300.0) == interval_slot_start(1000, 300.0)


def test_next_slot_strictly_future():
    slot, run_at = _next_interval_slot(NOW, 300.0)
    assert run_at > NOW
    assert slot == interval_slot(NOW, 300.0) + 1
    # Non-integer interval float boundary stays strictly future.
    start = interval_slot_start(1000, 33.3)
    slot2, run_at2 = _next_interval_slot(start, 33.3)
    assert run_at2 > start
    assert slot2 >= 1001


def test_eligible_judgement():
    job = {
        "payload": {"interval_seconds": 300.0},
        "run_at": (NOW + timedelta(seconds=60)).isoformat(),
    }
    assert _interval_chain_eligible(job, now=NOW, interval=300.0) is True
    far = {
        "payload": {"interval_seconds": 300.0},
        "run_at": (NOW + timedelta(seconds=301)).isoformat(),
    }
    assert _interval_chain_eligible(far, now=NOW, interval=300.0) is False
    wrong = {"payload": {"interval_seconds": 60.0}, "run_at": NOW.isoformat()}
    assert _interval_chain_eligible(wrong, now=NOW, interval=300.0) is False
    assert _interval_chain_eligible({}, now=NOW, interval=300.0) is False
    bad = {"payload": {"interval_seconds": 300.0}, "run_at": "junk"}
    assert _interval_chain_eligible(bad, now=NOW, interval=300.0) is False


def test_slot_errors_preserved():
    with pytest.raises(ZeroDivisionError):
        interval_slot(NOW, 0.0)
    with pytest.raises(ValueError, match="cannot convert float NaN"):
        interval_slot(NOW, float("nan"))
    assert interval_slot(NOW, float("inf")) == 0


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        interval_slot(NOW, 300.0)
