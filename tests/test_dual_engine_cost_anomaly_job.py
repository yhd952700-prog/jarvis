"""cost anomaly daily job slot judgement sole authority is TS core (174A)."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

import pytest

from src.dual_engine import cost_anomaly_job_judgement as contract
from src.tasks import cost_anomaly_job as caj


def test_slot_and_job_key_by_ts_core():
    now = datetime(2026, 12, 22, 3, 0, 0)
    slot, run_at = caj._next_slot(now)
    assert run_at == datetime(2026, 12, 23, 0, 0, 0)
    assert caj._job_key(slot) == f"jarvis.cost_anomaly.daily:{slot}"
    aware = now.replace(tzinfo=timezone(timedelta(hours=8)))
    slot2, run_at2 = caj._next_slot(aware)
    assert run_at2 > datetime(2026, 12, 21, 19, 0, 0)
    assert slot2 in (slot - 1, slot)


def test_seed_and_daily_chain(monkeypatch):
    enqueued = []
    audits = []

    class Scheduler:
        owner = "test"

        def now(self):
            return datetime(2026, 12, 22, 3, 0, 0)

        async def enqueue_async(self, job, **kw):
            enqueued.append((job, kw))

        def converge_singleton_job(self, job, **kw):
            enqueued.append((job, kw))
            return {"job_id": 7.9}

        def audit_event(self, *args):
            audits.append(args)

    monkeypatch.setattr(caj, "_usage_rows", list)
    monkeypatch.setattr(
        caj, "_scan_and_pause",
        lambda rows: {"tier": "ok", "anomalies": [1, 2], "actions": []})
    result = asyncio.run(caj.cost_anomaly_daily(Scheduler()))
    assert result["tier"] == "ok"
    assert result["anomalies"] == 2
    assert result["actions"] == []
    assert result["next_run_at"] == "2026-12-23T00:00:00"
    assert enqueued[0][1]["priority"] == "low"
    assert caj.seed_cost_anomaly(Scheduler()) == 7
    assert audits[-1][1] == "success"


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    now = datetime(2026, 12, 22, 3, 0, 0)
    with pytest.raises(contract.SidecarUnavailableError):
        caj._next_slot(now)
    with pytest.raises(contract.SidecarUnavailableError):
        caj._job_key(1)
