"""intel weekly scheduling judgement sole authority is the TS core (173A)."""
from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from src.dual_engine import intel_weekly_judgement as contract
from src.intel import scheduling


def test_weekly_judgement_by_ts_core(monkeypatch):
    now = datetime(2026, 11, 6, 3, 0, 0)
    assert scheduling.next_weekly_run(now) == now + timedelta(days=7)
    assert scheduling.weekly_job_key(datetime(2026, 11, 13, 3, 0)) == (
        "jarvis.intel.weekly_scan:2026-W46")
    assert scheduling._allow_network(True) is True
    assert scheduling._allow_network(False) is False
    monkeypatch.setenv("JARVIS_INTEL_ALLOW_NETWORK", " Yes ")
    assert scheduling._allow_network(None) is True
    monkeypatch.setenv("JARVIS_INTEL_ALLOW_NETWORK", "0")
    assert scheduling._allow_network(None) is False
    monkeypatch.delenv("JARVIS_INTEL_ALLOW_NETWORK")
    assert scheduling._allow_network(None) is False


def test_scheduler_now_and_seed_source(monkeypatch):
    marker = datetime(2026, 11, 6, 3, 0, 0)

    class WithNow:
        _now = staticmethod(lambda: marker)

    class WithoutNow:
        pass

    assert scheduling.scheduler_now(WithNow()) == marker
    assert isinstance(scheduling.scheduler_now(WithoutNow()), datetime)


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    now = datetime(2026, 11, 6, 3, 0, 0)
    with pytest.raises(contract.SidecarUnavailableError):
        scheduling.next_weekly_run(now)
    with pytest.raises(contract.SidecarUnavailableError):
        scheduling.weekly_job_key(now)
    with pytest.raises(contract.SidecarUnavailableError):
        scheduling._allow_network(None)
    with pytest.raises(contract.SidecarUnavailableError):
        scheduling.scheduler_now(object())
