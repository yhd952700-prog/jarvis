"""Ledger check C: economy batch ledger faces fail closed."""
import copy

import pytest

import src.ai.economy as economy
from src.ai.economy import BillingEngine


def _billing(monkeypatch, verdict):
    calls = []

    def fake(method, params):
        calls.append((method, params))
        return copy.deepcopy(verdict)

    monkeypatch.setattr(economy, "_call", fake)
    return BillingEngine({"m": 1.0}), calls


def _ok_verdict():
    return {
        "models": [{
            "identity": 0, "unknown": False,
            "tokens_in": {"value": 1}, "tokens_out": {"value": 2},
            "tokens_cache_read": {"value": 0},
            "tokens_cache_write": {"value": 0},
            "total_tokens": {"value": 3}, "cost": 0.5,
            "pricing_status": "priced",
        }],
        "unknown_identities": [], "total_tokens": {"value": 3},
        "model_count": 1, "known_count": 1, "total_cost": 0.5,
        "total_cost_complete": True,
    }


@pytest.mark.parametrize("rows", [
    "abc", {"m": 1}, None, 42, [("m", 1)], [("m", 1, 2, 0, 0, 0)],
    [(["secret"], 1, 2)], [(("secret",), 1, 2)], [("", 1, 2)],
    [("x" * 300, 1, 2)], ["m12"], [None],
])
def test_ledger_report_garbage_rows_refused_no_call(monkeypatch, rows):
    billing, calls = _billing(monkeypatch, _ok_verdict())
    with pytest.raises(ValueError):
        billing.ledger_report(rows)
    assert calls == []


@pytest.mark.parametrize("rows", ["abc", None, [("m",)], [(["x"], 1, 2)]])
def test_estimate_costs_garbage_rows_refused_no_call(monkeypatch, rows):
    billing, calls = _billing(monkeypatch, {"rows": []})
    with pytest.raises(ValueError):
        billing.estimate_costs(rows)
    assert calls == []


def test_has_price_garbage_model_is_false(monkeypatch):
    billing, _ = _billing(monkeypatch, {})
    assert billing.has_price(["m"]) is False
    assert billing.has_price({"secret": 1}) is False
    assert billing.has_price("m") is True
    assert billing.has_price("nope") is False


def test_ledger_report_ok_and_generator_rows(monkeypatch):
    billing, _ = _billing(monkeypatch, _ok_verdict())
    report = billing.ledger_report(iter([("m", 1, 2)]))
    assert report["models"]["m"]["cost"] == 0.5
    assert report["model_count"] == 1


@pytest.mark.parametrize("mutate", [
    lambda v: v["models"][0].update(identity=99),
    lambda v: v["models"][0].update(identity="x"),
    lambda v: v["models"][0].update(unknown="false"),
    lambda v: v["models"][0].update(cost={"secret": 1}),
    lambda v: v["models"][0].update(cost=-1),
    lambda v: v["models"][0].update(pricing_status={"secret": 1}),
    lambda v: v.update(unknown_identities=[99]),
    lambda v: v.update(model_count="x"),
    lambda v: v.update(total_cost_complete="false"),
    lambda v: v.update(error={"row": "x", "code": "weird"}),
])
def test_ledger_report_tampered_verdict_fail_closed(monkeypatch, mutate):
    verdict = _ok_verdict()
    mutate(verdict)
    billing, _ = _billing(monkeypatch, verdict)
    with pytest.raises(RuntimeError):
        billing.ledger_report([("m", 1, 2)])


def test_ledger_report_non_dict_verdict_fail_closed(monkeypatch):
    billing, _ = _billing(monkeypatch, [])
    with pytest.raises(RuntimeError):
        billing.ledger_report([("m", 1, 2)])


@pytest.mark.parametrize("verdict", [
    {"rows": []},
    {"rows": [{"unknown": "false", "cost": 0.5}]},
    {"rows": [{"unknown": False, "cost": {"secret": 1}}]},
    {"rows": [{"unknown": False, "cost": -1}]},
    [],
])
def test_estimate_costs_tampered_verdict_fail_closed(monkeypatch, verdict):
    billing, _ = _billing(monkeypatch, verdict)
    with pytest.raises(RuntimeError):
        billing.estimate_costs([("m", 1, 2)])


def test_estimate_costs_ok(monkeypatch):
    billing, _ = _billing(monkeypatch, {"rows": [
        {"unknown": False, "cost": {"value": 0.5},
         "cache_read": 0, "cache_write": 0,
         "pricing_status": "priced"},
        {"unknown": True, "cost": None,
         "cache_read": 0, "cache_write": 0,
         "pricing_status": "unknown"},
    ]})
    assert billing.estimate_costs([("m", 1, 2), ("nope", 1, 2)]) == [0.5, None]
