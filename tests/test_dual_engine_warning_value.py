"""Warning value judgement TS sole authority (dual336 A)."""
from __future__ import annotations

from decimal import Decimal

import src.dual_engine.warning_value_judgement as contract
from src.common.warning_value import (
    alert_type_or_none, count_or_none, epoch_or_none,
    finite_or_none, severity_or_none, state_or_none)
from src.observability.alerts.models import (
    AlertSeverity, AlertState, AlertType)

NAN = float("nan")
INF = float("inf")


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_warning_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert severity_or_none(" high ") is AlertSeverity.HIGH
    assert severity_or_none(AlertSeverity.LOW) is AlertSeverity.LOW
    assert state_or_none("ﬁring") is AlertState.FIRING
    assert alert_type_or_none("metric_threshold") \
        is AlertType.METRIC_THRESHOLD
    assert epoch_or_none(1700000000.5) == 1700000000.5
    assert epoch_or_none(0) == 0.0
    assert finite_or_none(-2.5) == -2.5
    assert finite_or_none(Decimal("3.5")) == 3.5
    assert finite_or_none(True) == 1.0
    assert count_or_none(3) == 3
    assert count_or_none(1000) == 1000


def test_bad_warning_refuses(monkeypatch):
    _resident(monkeypatch)
    assert severity_or_none("junk") is None
    assert severity_or_none(None) is None
    assert state_or_none(3) is None
    for bad in (NAN, INF, -1.0, True, "123", None,
                Decimal("5"), 10 ** 400):
        assert epoch_or_none(bad) is None
    for bad in (NAN, INF, "3.5", None, [1], 10 ** 400):
        assert finite_or_none(bad) is None
    for bad in (0, 1001, -5, True, 3.0, "3", None):
        assert count_or_none(bad) is None


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    assert severity_or_none("HIGH") is None
    assert epoch_or_none(1700000000) is None
    assert finite_or_none(1.5) is None
    assert count_or_none(3) is None
