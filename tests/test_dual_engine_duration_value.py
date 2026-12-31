"""Duration value judgement TS sole authority (dual327 A)."""
from __future__ import annotations

import math
from decimal import Decimal

import src.dual_engine.duration_value_judgement as contract
from src.common.duration_value import (
    MAX_DURATION_SECONDS,
    bounded_duration,
    clamped_duration,
    duration_or_default,
)


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_bounded_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert bounded_duration(0) == 0.0
    assert math.copysign(1, bounded_duration(-0.0)) == -1
    assert bounded_duration(" 60 ") == 60.0
    assert bounded_duration(Decimal("1.5")) == 1.5
    assert bounded_duration(MAX_DURATION_SECONDS) == MAX_DURATION_SECONDS
    assert bounded_duration(MAX_DURATION_SECONDS + 1) is None
    assert bounded_duration(9, low=10, high=900) is None
    assert bounded_duration(60, low=10, high=900) == 60.0
    assert bounded_duration(math.inf) is None
    assert bounded_duration(math.nan) is None
    assert bounded_duration(True) is None
    assert bounded_duration(None) is None
    assert bounded_duration("x") is None
    assert bounded_duration(10**400) is None


def test_default_and_clamped_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert duration_or_default(math.nan, 30.0) == 30.0
    assert duration_or_default(60, 30.0) == 60.0
    assert duration_or_default(-1, 30.0) == 30.0
    assert clamped_duration(99999, default=30.0, low=10, high=900) == 900.0
    assert clamped_duration(-5, default=30.0, low=10, high=900) == 10.0
    assert clamped_duration(math.nan, default=30.0) == 30.0
    assert clamped_duration(math.inf, default=30.0) == 30.0
    assert clamped_duration(True, default=30.0) == 30.0


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    # Never a fabricated duration without the core.
    assert bounded_duration(60) is None
    assert duration_or_default(60, 30.0) == 30.0
    assert clamped_duration(60, default=30.0) == 30.0
