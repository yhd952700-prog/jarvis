"""Count value judgement TS sole authority (dual329 A)."""
from __future__ import annotations

import math
from decimal import Decimal

import src.dual_engine.count_value_judgement as contract
from src.common.count_value import MAX_COUNT, nonneg_int


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_nonneg_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert nonneg_int(0) == 0
    assert nonneg_int(5.9) == 5
    assert nonneg_int(-0.0) == 0
    assert nonneg_int(" 10 ") == 10
    assert nonneg_int(Decimal("1.5")) == 1
    assert nonneg_int(2**62) == 2**62
    # Above the ceiling clamps, never wraps or raises.
    assert nonneg_int(2**63) == MAX_COUNT
    assert nonneg_int(10**30) == MAX_COUNT


def test_bad_counts_land_on_default(monkeypatch):
    _resident(monkeypatch)
    # Negative counts are malformed, not clamped to 0.
    assert nonneg_int(-1, 7) == 7
    assert nonneg_int(-0.5, 7) == 7
    assert nonneg_int(math.inf, 7) == 7
    assert nonneg_int(math.nan, 7) == 7
    assert nonneg_int(True, 7) == 7
    assert nonneg_int(None, 7) == 7
    assert nonneg_int("x", 7) == 7
    assert nonneg_int(10**400, 7) == 7


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    # Never a fabricated count without the core.
    assert nonneg_int(5, 7) == 7
    assert nonneg_int(5) == 0
