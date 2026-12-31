"""Usage-check residual guard (2026-12-27).

BillingEngine price-table / model identity / tampered usage
aggregate / usage_report verdict / EconomyEngine composition
shapes. Core calls are faked at the adapter seam; judgement
under test is the Python shape authority.
"""
import pytest

import src.ai.economy as economy


def _fake_core(monkeypatch, usage_verdict=None):
    def fake(method, params):
        if method == "price":
            return {"unknown": False,
                    "cost": {"status": "ok", "value": 1.5},
                    "cache_read": 0, "cache_write": 0,
                    "pricing_status": "priced"}
        if method == "usage_report":
            return usage_verdict or {
                "rows": [{"unknown": False, "cost": 1.5,
                          "pricing_status": "priced"}],
                "unknown_indices": [],
                "total_tokens": {"status": "ok", "value": 20},
                "model_count": 1, "known_count": 1,
                "total_cost": 1.5, "total_cost_complete": True}
        if method == "execute_plan":
            return {"action": "estimate"} if params.get(
                "estimated_unknown") is None else {
                    "action": "reserve"}
        if method == "execute_outcome":
            return {"action": "consume"}
        return {}
    monkeypatch.setattr(economy, "_call", fake)


def test_price_table_garbage_refused(monkeypatch):
    _fake_core(monkeypatch)
    for bad in ([("m", 1)], "m", None, {("x",): 1},
                {"m": {"input": 1, "api_key": "SECRET"}},
                {"": 1}, {"m": True}, {"m": "1"},
                {"m": float("inf")}, {"m": -1}):
        with pytest.raises((TypeError, ValueError)):
            economy.BillingEngine(bad)


def test_price_table_clean_copy(monkeypatch):
    _fake_core(monkeypatch)
    table = {"m": {"input": 1, "output": 2}}
    engine = economy.BillingEngine(table)
    table["m"]["input"] = 999
    table["evil"] = 1
    assert engine.has_price("m")
    assert not engine.has_price("evil")
    assert engine._price_table["m"]["input"] == 1


def test_model_identity_judged(monkeypatch):
    _fake_core(monkeypatch)
    engine = economy.BillingEngine({"m": 1})
    for bad in (["m"], {"api_key": "SECRET"}, "", None, 7,
                "x" * 10000, "a\nb"):
        with pytest.raises((TypeError, ValueError)):
            engine.estimate_cost(bad, 10, 10)
        with pytest.raises((TypeError, ValueError)):
            engine.record_usage(bad, 10, 10)
    assert engine._usage == {}


def test_tampered_usage_report_fail_closed(monkeypatch):
    _fake_core(monkeypatch)
    engine = economy.BillingEngine({"m": 1})
    engine.record_usage("m", 10, 10)
    engine._usage["m"]["tokens_in"] = "SECRET"
    with pytest.raises(RuntimeError):
        engine.usage_report()
    engine._usage = "garbage"
    with pytest.raises(RuntimeError):
        engine.usage_report()


def test_usage_report_verdict_judged(monkeypatch):
    _fake_core(monkeypatch, usage_verdict={
        "rows": [{"unknown": "false", "cost": "9",
                  "pricing_status": "priced"}],
        "unknown_indices": [99],
        "total_tokens": {"status": "ok", "value": 5},
        "model_count": "1", "known_count": 1,
        "total_cost": "7", "total_cost_complete": "false"})
    engine = economy.BillingEngine({"m": 1})
    engine.record_usage("m", 10, 10)
    with pytest.raises(RuntimeError):
        engine.usage_report()


def test_economy_composition_judged(monkeypatch):
    _fake_core(monkeypatch)
    billing = economy.BillingEngine({"m": 1})
    with pytest.raises((TypeError, ValueError)):
        economy.EconomyEngine(object(), billing)
    with pytest.raises((TypeError, ValueError)):
        economy.EconomyEngine(billing, object())
