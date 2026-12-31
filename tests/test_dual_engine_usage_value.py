"""Usage value judgement TS sole authority (dual346 A)."""
from __future__ import annotations

import src.dual_engine.usage_value_judgement as contract
from src.common import usage_value as uv

NAN = float("nan")
INF = float("inf")


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_usage_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert uv.cache_within_input(100, 80, 50) == (80, 20)
    assert uv.cache_within_input(100, 30, 40) == (30, 40)
    assert uv.cache_within_input(0, 5, 5) == (0, 0)
    assert uv.usage_days_or_none(0) == 0
    assert uv.usage_days_or_none(30) == 30
    assert uv.usage_days_or_none(36500) == 36500
    assert uv.usage_days_or_none(99999) == 36500
    assert uv.usage_days_or_none(30.0) == 30
    assert uv.usage_days_or_none("30") == 30
    assert uv.usage_days_or_none(" +30 ") == 30
    assert uv.usage_days_or_none("-0") == 0
    assert uv.stored_tokens(0) == 0
    assert uv.stored_tokens(12) == 12
    assert uv.stored_tokens(12.9) == 12
    assert uv.stored_tokens(10 ** 12) == 10 ** 12
    assert uv.stored_tokens(10 ** 13) == 10 ** 12
    assert uv.stored_estimated(True) is True
    assert uv.stored_estimated(1) is True


def test_bad_usage_refused_or_zero(monkeypatch):
    _resident(monkeypatch)
    for bad in (True, -1, 30.5, NAN, INF, None, [30],
                "", "x", "3.0", "+-30", "--30", "²"):
        assert uv.usage_days_or_none(bad) is None
    for bad in (True, -1, -0.5, NAN, INF, None, [12],
                "12", b"12"):
        assert uv.stored_tokens(bad) == 0
    for bad in (False, 0, 2, 1.0, "1", "false", None, [1]):
        assert uv.stored_estimated(bad) is False
    assert uv.cache_within_input(100, True, 5) == (0, 0)
    assert uv.cache_within_input(100, 5.0, 5) == (0, 0)
    assert uv.cache_within_input(10 ** 20, 5, 5) == (0, 0)


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    assert uv.cache_within_input(100, 80, 50) == (0, 0)
    assert uv.usage_days_or_none(30) is None
    assert uv.stored_tokens(12) == 0
    assert uv.stored_estimated(True) is False
