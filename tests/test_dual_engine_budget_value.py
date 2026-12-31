"""Budget value judgement TS sole authority (dual341 A)."""
from __future__ import annotations

import pytest

import src.dual_engine.budget_value_judgement as contract
from src.common.budget_value import (
    cost_limit_or_none, limit_int_or_none, release_grant,
    stored_release_extra, warn_ratio_or_none)

NAN = float("nan")
INF = float("inf")


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_budget_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert limit_int_or_none(None, 100) is None
    assert limit_int_or_none("", 100) is None
    assert limit_int_or_none(" 5 ", 100) == 5
    assert limit_int_or_none(5.0, 100) == 5
    assert cost_limit_or_none(None) is None
    assert cost_limit_or_none("1.5") == 1.5
    # round-half-even, as Python round() did
    assert cost_limit_or_none(0.0078125) == 0.007812
    assert warn_ratio_or_none(0.8) == 0.8
    assert warn_ratio_or_none(None) is None
    grant = release_grant(2, 3, 4, 24, " Hughes 放行 ")
    assert grant == {"extra_cost": 2.0, "extra_calls": 3,
                     "extra_tokens": 4, "hours": 24.0,
                     "reason": "Hughes 放行"}
    extra = stored_release_extra([
        {"extra_cost": 1e308, "extra_calls": 5},
        {"extra_cost": -3, "extra_calls": 2.5,
         "extra_tokens": 7}])
    assert extra == {"extra_calls": 7.5, "extra_tokens": 7.0,
                     "extra_cost": 1e9}


def test_bad_budget_raises(monkeypatch):
    _resident(monkeypatch)
    for bad in (True, 1.5, "1.5", "abc", -1, 101, 10 ** 400,
                NAN, INF, [1]):
        with pytest.raises(ValueError):
            limit_int_or_none(bad, 100)
    for bad in (True, "nan", "inf", -1, 1e9 + 1, 10 ** 400,
                NAN, INF, [1]):
        with pytest.raises(ValueError):
            cost_limit_or_none(bad)
    for bad in (True, 0, 1, NAN, INF, 10 ** 400, [1]):
        with pytest.raises(ValueError):
            warn_ratio_or_none(bad)
    for kwargs in ({"extra_cost": "5"}, {"extra_cost": True},
                   {"extra_cost": 1e308},
                   {"extra_calls": 1.9},
                   {"extra_cost": 1, "hours": "24"},
                   {"extra_cost": 1, "hours": 0},
                   {"hours": 24}):
        with pytest.raises(ValueError):
            release_grant(kwargs.get("extra_cost", 0),
                          kwargs.get("extra_calls", 0),
                          kwargs.get("extra_tokens", 0),
                          kwargs.get("hours", 24),
                          kwargs.get("reason"))
    assert stored_release_extra("garbage") == {
        "extra_calls": 0.0, "extra_tokens": 0.0,
        "extra_cost": 0.0}


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    # Never read unlimited when the core is down.
    with pytest.raises(ValueError):
        limit_int_or_none(5, 100)
    with pytest.raises(ValueError):
        limit_int_or_none(None, 100)
    with pytest.raises(ValueError):
        cost_limit_or_none(5)
    with pytest.raises(ValueError):
        warn_ratio_or_none(0.8)
    with pytest.raises(ValueError):
        release_grant(2, 0, 0, 24, None)
    assert stored_release_extra(
        [{"extra_cost": 5}])["extra_cost"] == 0.0
