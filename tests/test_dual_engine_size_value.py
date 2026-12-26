"""Size value judgement TS sole authority (dual328 A)."""
from __future__ import annotations

import math
from decimal import Decimal

import src.dual_engine.size_value_judgement as contract
from src.common.size_value import (
    bounded_size,
    clamped_size,
    size_or_default,
)


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_bounded_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert bounded_size(0) == 0
    assert bounded_size(5.9) == 5
    assert bounded_size(-0.5) is None
    assert bounded_size(" 10 ") == 10
    assert bounded_size(Decimal("1.5")) == 1
    assert bounded_size(2**62) == 2**62
    assert bounded_size(2**63) is None
    assert bounded_size(5, low=10) is None
    assert bounded_size(50, high=10) is None
    assert bounded_size(math.inf) is None
    assert bounded_size(math.nan) is None
    assert bounded_size(True) is None
    assert bounded_size(None) is None
    assert bounded_size("x") is None
    assert bounded_size(10**400) is None


def test_default_and_clamped_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert size_or_default(math.nan, 7) == 7
    assert size_or_default(-1, 7) == 7
    assert size_or_default(5, 7) == 5
    assert clamped_size(50, default=7, low=1, high=10) == 10
    assert clamped_size(-5, default=7, low=1, high=10) == 1
    assert clamped_size(math.nan, default=7, low=1, high=10) == 7
    assert clamped_size(math.inf, default=7, low=1, high=10) == 7
    assert clamped_size(True, default=7, low=1, high=10) == 7


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    # Never a fabricated size without the core; a bad limit
    # must land on the safe default, never 0 = unlimited.
    assert bounded_size(5) is None
    assert size_or_default(5, 7) == 7
    assert clamped_size(5, default=7) == 7
