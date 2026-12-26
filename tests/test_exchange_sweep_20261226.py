"""Exchange-rate judgement sweep (2026-12-26).

FX conversion authority is the TS money-time core; the Python
adapter only probes typed facts. Defects pinned here: a
same-currency snapshot with rate != 1 silently created money,
unbounded rates (1e10000 / 1e-10000 / huge digit strings) were
accepted into exact BigInt arithmetic, a float rate was accepted
despite the no-float-money rule, non-text source / non-dict
snapshot crashed or passed by str() coercion, and max_age was
not an integer bound at the core.
"""
from __future__ import annotations

import pytest

import src.dual_engine.money_time_judgement as contract
from src.common.money_time import Money, convert_money

NOW = "2026-12-23T10:00:00Z"
SNAP = {"from": "USD", "to": "CNY", "rate": "7.20",
        "source": "manual", "as_of_utc": "2026-12-23T09:00:00Z"}


@pytest.fixture(autouse=True)
def _resident_core(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def _convert(snap, to="CNY", **kw):
    kw.setdefault("now_utc", NOW)
    kw.setdefault("max_age_seconds", 86400)
    return convert_money(Money(minor=10000, currency="USD"),
                         to, snap, **kw)


def test_same_currency_rate_must_be_one():
    snap = {**SNAP, "to": "USD", "rate": "2"}
    with pytest.raises(ValueError):
        _convert(snap, to="USD")
    snap = {**SNAP, "to": "USD", "rate": "1.00"}
    assert _convert(snap, to="USD").minor == 10000


def test_rate_magnitude_bounded():
    for rate in ("1e10000", "1e-10000", "10000000000",
                 "0.0000000001", "9" * 5000, "1e31"):
        with pytest.raises(ValueError):
            _convert({**SNAP, "rate": rate})
    # Generous real-world band still converts (USD->VND scale).
    out = _convert({**SNAP, "to": "VND", "rate": "26300"},
                   to="VND")
    assert out.minor == 2630000


def test_rate_exact_types_only():
    for rate in (7.2, True, None, ["7.2"], "1_0", "NaN",
                 "Infinity", 10 ** 5000):
        with pytest.raises(ValueError):
            _convert({**SNAP, "rate": rate})
    assert _convert({**SNAP, "rate": 7}).minor == 70000


def test_snapshot_typing_fail_closed():
    for snap in (None, [], "USD", {**SNAP, "source": 123},
                 {**SNAP, "source": ["manual"]},
                 {**SNAP, "from": 123},
                 {**SNAP, "as_of_utc": 123}):
        with pytest.raises(ValueError):
            _convert(snap)


def test_registration_doc_present():
    # docs/EXCHANGE-SWEEP-20261226.md is the sweep record;
    # guard-check requires dated docs be referenced.
    import os
    root = os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))
    assert os.path.exists(os.path.join(
        root, "docs/EXCHANGE-SWEEP-20261226.md"))


def test_max_age_integer_bound():
    for age in (-1, 3600.5, True, 86400 * 31, "86400"):
        with pytest.raises(ValueError):
            _convert(SNAP, max_age_seconds=age)
    assert _convert(SNAP, max_age_seconds=3600).minor == 72000
