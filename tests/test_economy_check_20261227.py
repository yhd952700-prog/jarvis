"""Economy-check residual guard (2026-12-27).

Budget/Billing/Economy tampered state and verdict refill
shapes not covered by usage/billing-b: subclass fakes,
garbage plan/outcome actions, negative/NaN cost, cache
verdict poisoning, ratio garbage, fact-error secret ride,
verdict-error secret ride. Core faked at adapter seam with
real TS shapes (priced/estimate/reserve/consume).
"""
import logging

import pytest

import src.ai.economy as economy

@pytest.fixture(autouse=True)
def _silence_logging():
    # Module-scope logging.disable() leaked process-wide
    # and silenced later tests in the shard (desktop
    # logging guard); scope it to this module's tests.
    logging.disable(logging.CRITICAL)
    yield
    logging.disable(logging.NOTSET)


SECRET = "api_key=SECRETVALUE"


def _fake_core(monkeypatch, state=None):
    state = state or {}

    def fake(method, params):
        if method == "budget_init":
            return {"total": {"status": "ok", "value": 100.0}}
        if method == "budget_report":
            return state["report"] if "report" in state else {
                "remaining": {"status": "ok", "value": 90},
                "reserved": {"status": "ok", "value": 5},
                "reserved_count": 1,
                "total": {"status": "ok", "value": 100},
                "consumed": {"status": "ok", "value": 10},
                "blocked": 0.0}
        if method in ("budget_reserve", "budget_consume",
                      "budget_release"):
            return {"accepted": True}
        if method == "cache_ratios":
            return state["ratios"] if "ratios" in state else {
                "read_ratio": 0.1, "write_ratio": 1.25}
        if method == "price":
            return state["price"] if "price" in state else {
                "unknown": False,
                "cost": {"status": "ok", "value": 1.5},
                "cache_read": 0, "cache_write": 0,
                "pricing_status": "priced"}
        if method == "execute_plan":
            if "plan" in state:
                return state["plan"]
            return {"action": "blocked"} if params.get(
                "blocked") else {"action": "estimate"} if (
                    params.get("estimated_unknown") is None
                ) else {"action": "reserve"}
        if method == "execute_outcome":
            return state.get("outcome") or {"action": "consume"}
        return {}
    monkeypatch.setattr(economy, "_call", fake)
    return state


def test_subclass_composition_refused(monkeypatch):
    _fake_core(monkeypatch)

    class FakeBudget(economy.BudgetEngine):
        def __init__(self):
            pass

    class FakeBilling(economy.BillingEngine):
        def __init__(self):
            pass

    with pytest.raises(TypeError):
        economy.EconomyEngine(
            FakeBudget(), economy.BillingEngine({"m": 1}))
    with pytest.raises(TypeError):
        economy.EconomyEngine(
            economy.BudgetEngine(100), FakeBilling())


def test_execute_garbage_action_and_model_fail_closed(monkeypatch):
    state = _fake_core(monkeypatch)
    for plan in ({"action": "garbage"}, {}, {"action": 1}):
        state["plan"] = plan
        eng = economy.EconomyEngine(
            economy.BudgetEngine(100),
            economy.BillingEngine({"m": 1}))
        with pytest.raises(RuntimeError):
            eng.execute("m", 10, 10)
    state.pop("plan")
    state["outcome"] = {"action": "garbage"}
    eng = economy.EconomyEngine(
        economy.BudgetEngine(100), economy.BillingEngine({"m": 1}))
    with pytest.raises(RuntimeError):
        eng.execute("m", 10, 10)
    state.pop("outcome")
    state["plan"] = {"action": "blocked"}
    eng = economy.EconomyEngine(
        economy.BudgetEngine(100), economy.BillingEngine({"m": 1}))
    with pytest.raises((TypeError, ValueError)):
        eng.execute({"api_key": SECRET}, 10, 10)


def test_price_verdict_judged(monkeypatch):
    state = _fake_core(monkeypatch)
    bad_prices = [
        {"unknown": "false",
         "cost": {"status": "ok", "value": 1},
         "cache_read": 0, "cache_write": 0,
         "pricing_status": "priced"},
        {"unknown": False,
         "cost": {"status": "ok", "value": -5},
         "cache_read": 0, "cache_write": 0,
         "pricing_status": "priced"},
        {"unknown": False,
         "cost": {"status": "ok", "value": "nan"},
         "cache_read": 0, "cache_write": 0,
         "pricing_status": "priced"},
        {"unknown": False,
         "cost": {"status": "ok", "value": 1},
         "cache_read": -999, "cache_write": float("inf"),
         "pricing_status": "priced"},
        {"unknown": False,
         "cost": {"status": "ok", "value": 1},
         "cache_read": {"api_key": SECRET},
         "cache_write": 0, "pricing_status": "priced"},
        {"unknown": False,
         "cost": {"status": "ok", "value": 1},
         "cache_read": 0, "cache_write": 0,
         "pricing_status": {"api_key": SECRET}},
        {"unknown": True, "cost": None,
         "cache_read": 0, "cache_write": 0,
         "pricing_status": "priced"},
    ]
    for price in bad_prices:
        state["price"] = price
        engine = economy.BillingEngine({"m": 1})
        with pytest.raises(RuntimeError):
            engine.estimate_cost("m", 10, 10)
        with pytest.raises(RuntimeError):
            engine.record_usage("m", 10, 10)
        assert engine._usage == {}


def test_cache_ratios_judged(monkeypatch):
    state = _fake_core(monkeypatch)
    assert economy.BillingEngine.cache_ratios("m") == (0.1, 1.25)
    for ratios in ({"read_ratio": -1, "write_ratio": 99},
                   {"read_ratio": float("nan"),
                    "write_ratio": 0},
                   {"read_ratio": True, "write_ratio": 0},
                   {"read_ratio": SECRET, "write_ratio": 0},
                   {}):
        state["ratios"] = ratios
        with pytest.raises(RuntimeError) as caught:
            economy.BillingEngine.cache_ratios("m")
        assert SECRET not in str(caught.value)
    state.pop("ratios")
    with pytest.raises((TypeError, ValueError)):
        economy.BillingEngine.cache_ratios({"api_key": SECRET})


def test_budget_tampered_state_fail_closed(monkeypatch):
    _fake_core(monkeypatch)
    budget = economy.BudgetEngine(100)
    budget._reserved = {"r": -999}
    assert budget.consume("r") is False
    assert budget._consumed == 0.0
    budget._reserved = {"r": {"api_key": SECRET}}
    assert budget.consume("r") is False
    assert budget._consumed == 0.0
    budget._reserved = "abc"
    with pytest.raises(RuntimeError):
        budget.reserved_total()
    budget._reserved = {}
    budget._total = float("nan")
    with pytest.raises(RuntimeError):
        budget.remaining()
    budget._total = 100.0
    budget._blocked = "false"
    assert budget.blocked is True
    assert budget.reserve(10) is None


def test_budget_report_verdict_judged(monkeypatch):
    state = _fake_core(monkeypatch)
    state["report"] = {
        "remaining": {"status": "ok", "value": "nan"},
        "reserved": {"status": "ok", "value": -5},
        "reserved_count": "false",
        "total": {"status": "ok", "value": 100},
        "consumed": {"status": "ok", "value": -1},
        "blocked": "false"}
    budget = economy.BudgetEngine(100)
    with pytest.raises(RuntimeError):
        budget.usage_report()
    with pytest.raises(RuntimeError):
        budget.remaining()


def test_fact_and_verdict_errors_no_secret_ride(monkeypatch):
    _fake_core(monkeypatch)
    for fact in (economy._int_fact(SECRET),
                 economy._float_fact(SECRET)):
        assert SECRET not in str(fact)
    with pytest.raises(RuntimeError) as caught:
        economy._raise_verdict_error(
            {"error": {"code": "weird", "api_key": SECRET}}, {})
    assert SECRET not in str(caught.value)
    with pytest.raises(RuntimeError):
        economy._raise_verdict_error(
            {"error": {"code": "fact_error",
                       "field": "missing"}}, {})
    with pytest.raises(TypeError) as caught:
        economy._raise_verdict_error(
            {"error": {"code": "total_type",
                       "type_name": SECRET}}, {})
    assert SECRET not in str(caught.value)


def test_tampered_price_table_refused(monkeypatch):
    _fake_core(monkeypatch)
    engine = economy.BillingEngine({"m": 1})
    engine._price_table = {
        "m": {"input": {"api_key": SECRET}, "output": -1}}
    with pytest.raises(RuntimeError):
        engine.estimate_cost("m", 10, 10)
    engine._price_table = "garbage"
    with pytest.raises(RuntimeError):
        engine.estimate_cost("m", 10, 10)
    assert engine.has_price("m") is False
