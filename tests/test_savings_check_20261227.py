"""savings-check 20261227 guard: savings read faces fail closed.

Tampered verdicts / outcome shapes must never read as NaN/inf
savings, crash on containers, or count bool/huge tokens.
Unknown savings reads None (未知价), never a fabricated number.
"""
import pytest

from src.ai.auto_pick import _savings_value
from src.ai.context_compression import CompressionOutcome
from src.cost import metering


def test_verdict_savings_nonfinite_reads_unknown():
    for fact in ({"kind": "nan"}, {"kind": "inf"}, {"kind": "-inf"},
                 {"value": float("nan")}, {"value": float("inf")},
                 {"value": "1e999"}):
        assert _savings_value(fact) is None


def test_verdict_savings_garbage_shape_no_crash_no_fake():
    for fact in ({"value": {"api_key": "SECRET"}}, {"value": True},
                 {"value": "3"}, "garbage", 123, ["x"]):
        assert _savings_value(fact) is None
    # neg_zero only on true True; a real value still reads.
    assert _savings_value({"neg_zero": "false", "value": 3}) == 3.0
    assert _savings_value({"neg_zero": True, "value": 3}) == 0.0
    assert _savings_value({"value": 1.5}) == 1.5
    assert _savings_value(None) is None


def _outcome(before, after):
    return CompressionOutcome("t", "k", True, "r", 0, 0,
                              tokens_before=before, tokens_after=after)


def test_tokens_saved_garbage_reads_unknown():
    for before, after in ((True, 0), (100, -50), ({"x": 1}, 0),
                          (100, 10 ** 30), ("100", 0),
                          (float("nan"), 0), (100, True)):
        assert _outcome(before, after).tokens_saved is None
    assert _outcome(1000, 300).tokens_saved == 700
    assert _outcome(50, 100).tokens_saved == -50
    assert _outcome(None, 0).tokens_saved is None


def test_metering_savings_garbage_tokens_rejected():
    base = dict(actual_model="a", baseline_model="b",
                price_table={"a": 1.0, "b": 2.0})
    for tokens in (True, 10 ** 30, "1000", 1.5, {"x": 1}):
        with pytest.raises(ValueError):
            metering.savings_estimate(tokens_in=tokens, tokens_out=0,
                                      **base)
    ok = metering.savings_estimate(tokens_in=1000, tokens_out=0, **base)
    assert ok["savings"] == pytest.approx(1.0)


def test_metering_savings_tampered_outcome_no_nan(monkeypatch):
    monkeypatch.setattr(metering, "_judge", lambda *a, **k: {
        "mock": False, "actual_cost": {"api_key": "SECRET"},
        "baseline_cost": "nan", "savings": float("inf"),
        "pricing_status": "priced", "message_kind": ""})
    out = metering.savings_estimate(
        tokens_in=1000, tokens_out=0, actual_model="a",
        baseline_model="b", price_table={"a": 1.0, "b": 2.0})
    assert out["savings"] is None
    assert out["actual_cost"] is None
    assert out["baseline_cost"] is None
