"""Dual-engine breach window core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil
import time

import pytest


def _oneshot():
    from src.dual_engine.breach_window import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.breach_window as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_deadline_through_ts_core(ts_core):
    from src.compliance.gdpr import BreachStatus, DataBreachRecord
    from src.compliance.hipaa import BreachClassification, HipaaBreachRecord

    gdpr = DataBreachRecord(
        breach_id="g1", detected_at=1000.0, status=BreachStatus.DETECTED)
    assert gdpr.notification_deadline == 1000.0 + 72 * 3600
    hipaa = HipaaBreachRecord(
        breach_id="h1", detected_at=1000.0,
        classification=BreachClassification.BREACH)
    assert hipaa.notification_deadline == 1000.0 + 60 * 24 * 3600
    explicit = DataBreachRecord(
        breach_id="g2", detected_at=1000.0, status=BreachStatus.DETECTED,
        notification_deadline=123.0)
    assert explicit.notification_deadline == 123.0


def test_window_through_ts_core(ts_core):
    from src.compliance.gdpr import BreachStatus, DataBreachManager, DataBreachRecord

    now = time.time()
    manager = DataBreachManager()
    manager._breaches["open"] = DataBreachRecord(
        breach_id="open", detected_at=now, status=BreachStatus.DETECTED,
        notification_deadline=now + 3600)
    manager._breaches["closed"] = DataBreachRecord(
        breach_id="closed", detected_at=now - 7200,
        status=BreachStatus.DETECTED, notification_deadline=now - 3600)
    assert manager.is_within_72h_window("open") is True
    assert manager.is_within_72h_window("closed") is False
    assert manager.is_within_72h_window("missing") is False


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.breach_window as contract
    from src.compliance.gdpr import BreachStatus, DataBreachManager, DataBreachRecord
    from src.dual_engine.computer import SidecarUnavailableError

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(SidecarUnavailableError):
        DataBreachRecord(
            breach_id="g1", detected_at=1000.0,
            status=BreachStatus.DETECTED)
    manager = DataBreachManager()
    with pytest.raises(SidecarUnavailableError):
        manager.is_within_72h_window("missing")


def test_payload_cross_space_claim_refused(ts_core):
    from src.dual_engine.breach_window import GLOBAL_SPACE, BreachWindowRefusalError

    with pytest.raises(BreachWindowRefusalError) as caught:
        ts_core.call("window", GLOBAL_SPACE, {
            "breach_window_space_id": "other-space",
            "found": False,
            "now": {"value": 0},
            "notification_deadline": {"value": 0},
        })
    assert caught.value.reason == "space_mismatch"
