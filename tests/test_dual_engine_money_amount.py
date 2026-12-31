"""Money amount judgement TS sole authority (dual325 A)."""
from __future__ import annotations

import math
from decimal import Decimal

import src.dual_engine.money_amount_judgement as contract
from src.common.money_amount import (
    finite_nonnegative,
    finite_positive,
)


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_nonnegative_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert finite_nonnegative(0) == 0.0
    assert math.copysign(1, finite_nonnegative(-0.0)) == -1
    assert finite_nonnegative(" 1.5 ") == 1.5
    assert finite_nonnegative(Decimal("2.5")) == 2.5
    assert finite_nonnegative(-1) is None
    assert finite_nonnegative(math.inf) is None
    assert finite_nonnegative(math.nan) is None
    assert finite_nonnegative("inf") is None
    assert finite_nonnegative(True) is None
    assert finite_nonnegative(None) is None
    assert finite_nonnegative("x") is None
    assert finite_nonnegative(10**400) is None


def test_positive_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert finite_positive(0) is None
    assert finite_positive(-0.0) is None
    assert finite_positive("0.01") == 0.01


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    # Never a fabricated amount without the core.
    assert finite_nonnegative(1.5) is None
    assert finite_positive(1.5) is None
