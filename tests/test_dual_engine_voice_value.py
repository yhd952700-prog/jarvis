"""Voice value judgement TS sole authority (dual340 A)."""
from __future__ import annotations

import src.dual_engine.voice_value_judgement as contract
from src.common.voice_value import (
    budget_ms_or_default, char_count_or_zero, spend_usd_or_zero,
    timing_ms_or_none, transcribe_budget_ms_value)

NAN = float("nan")
INF = float("inf")


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_voice_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert budget_ms_or_default("5000", 3000) == 5000
    assert budget_ms_or_default(600000, 3000) == 600000
    assert transcribe_budget_ms_value(10, "") == 4500
    assert transcribe_budget_ms_value(10, "7000") == 7000
    assert spend_usd_or_zero("1.5") == 1.5
    # round-half-even, as Python round() did
    assert spend_usd_or_zero(0.0078125) == 0.007812
    assert char_count_or_zero(33.9) == 33
    assert timing_ms_or_none(123.0) == 123.0


def test_bad_voice_defaults(monkeypatch):
    _resident(monkeypatch)
    for bad in ("", "0", "-5", "abc", "999999999999", "5.0",
                None, True, NAN, INF, 0, -1, 5.5, 10 ** 400, [1]):
        assert budget_ms_or_default(bad, 3000) == 3000
    for bad in (NAN, INF, -5, None, True, "x"):
        assert transcribe_budget_ms_value(bad, "") == 2000
    assert transcribe_budget_ms_value(1e12, "") == 600000
    for bad in (None, True, "junk", NAN, INF, -3, [1]):
        assert spend_usd_or_zero(bad) == 0.0
    for bad in (None, True, "x", NAN, INF, -1):
        assert char_count_or_zero(bad) == 0
    assert char_count_or_zero(10 ** 12) == 10000000
    for bad in (None, True, "x", NAN, INF, -1, 1e15):
        assert timing_ms_or_none(bad) is None


def test_core_unavailable_fail_safe(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    assert budget_ms_or_default(5000, 3000) == 3000
    assert transcribe_budget_ms_value(10, "7000") == 2000
    assert spend_usd_or_zero(1.5) == 0.0
    assert char_count_or_zero(33) == 0
    assert timing_ms_or_none(123.0) is None
