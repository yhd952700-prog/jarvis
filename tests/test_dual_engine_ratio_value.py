"""Ratio value judgement TS sole authority (dual326 A)."""
from __future__ import annotations

import math
from decimal import Decimal

import src.dual_engine.ratio_value_judgement as contract
from src.common.ratio_value import (
    bounded_ratio,
    clamped_unit_ratio,
    percent_value,
    ratio_or_default,
    unit_ratio,
)


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_bounded_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert unit_ratio(0) == 0.0
    assert math.copysign(1, unit_ratio(-0.0)) == -1
    assert unit_ratio(" 0.25 ") == 0.25
    assert unit_ratio(Decimal("0.5")) == 0.5
    assert unit_ratio(80) is None
    assert percent_value(80) == 80.0
    assert percent_value(101) is None
    assert bounded_ratio(0.5, low=0.3, high=0.65) == 0.5
    assert bounded_ratio(0.2, low=0.3, high=0.65) is None
    assert unit_ratio(math.inf) is None
    assert unit_ratio(math.nan) is None
    assert unit_ratio(True) is None
    assert unit_ratio(None) is None
    assert unit_ratio("x") is None
    assert unit_ratio(10**400) is None


def test_default_and_clamped_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert ratio_or_default(math.nan, 0.6) == 0.6
    assert ratio_or_default(0.5, 0.6) == 0.5
    assert clamped_unit_ratio(2.0) == 1.0
    assert clamped_unit_ratio(-2.0) == 0.0
    assert clamped_unit_ratio(math.nan, default=0.5) == 0.5
    assert clamped_unit_ratio(math.inf, default=0.5) == 0.5
    assert clamped_unit_ratio(True, default=0.5) == 0.5


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    # Never a fabricated ratio without the core.
    assert unit_ratio(0.5) is None
    assert ratio_or_default(0.5, 0.6) == 0.6
    assert clamped_unit_ratio(2.0, default=0.5) == 0.5
