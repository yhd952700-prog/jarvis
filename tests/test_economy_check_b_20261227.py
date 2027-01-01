"""Economy-check-b residual guard (2026-12-27).

Shadow/invisible/consistency shapes economy-a left:
shadow reservation identities, -0.0, evil hooks, shadow
verdict fields/words, fabricated init/report/ledger/usage
verdicts, consume-failure execute, tampered aggregates,
secret type names, has_price shadow model.
"""
import logging
import math

import pytest

import src.ai.economy as economy
from src.common.economy_value import (
    budget_state_or_none, cache_ratio_or_none,
    economy_money_or_none, finite_number_or_none,
    plan_action_or_none, price_verdict_or_none,
    reservation_table_or_none)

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
            return state.get("init") or {
                "total": {"status": "ok", "value": 100.0}}
        if method == "budget_report":
            return state.get("report") or {
                "remaining": {"status": "ok", "value": 90},
                "reserved": {"status": "ok", "value": 5},
                "reserved_count": 1,
                "total": {"status": "ok", "value": 100},
                "consumed": {"status": "ok", "value": 10},
                "blocked": 0.0}
        if method in ("budget_reserve", "budget_consume",
                      "budget_release"):
            return {"accepted": True}
        if method == "price":
            return state.get("price") or {
                "unknown": False,
                "cost": {"status": "ok", "value": 1.5},
                "cache_read": 0, "cache_write": 0,
                "pricing_status": "priced"}
        if method == "execute_plan":
            return {"action": "blocked"} if params.get(
                "blocked") else {"action": "estimate"} if (
                    params.get("estimated_unknown") is None
                ) else {"action": "reserve"}
        if method == "execute_outcome":
            return {"action": "consume"}
        if method == "ledger_report":
            return state["ledger"]
        if method == "usage_report":
            return state["usage"]
        return {}
    monkeypatch.setattr(economy, "_call", fake)
    return state


def test_shadow_reservation_identity_refused():
    assert reservation_table_or_none({"res-1": 5}) == {
        "res-1": 5.0}
    for table in (
            {"res-1": 5, "ｒｅｓ-1": 7},
            {"a b": 5, "a\u00a0b": 7},
            {"rеs-1": 5}, {"\u3164": 5}, {"!!!": 5},
            {"sk-|abcdefghijklmnop": 5},
            {"global_legacy": 5}):
        assert reservation_table_or_none(table) is None

    class EvilStr(str):
        def __eq__(self, other):
            raise AssertionError("evil eq ran")

        def __hash__(self):
            return str.__hash__(self)

    class EvilDict(dict):
        def items(self):
            raise AssertionError("evil items ran")

    assert reservation_table_or_none(
        {EvilStr("r"): 5}) is None
    assert reservation_table_or_none(EvilDict()) is None
    assert plan_action_or_none(
        {"action": EvilStr("blocked")}) is None
    assert plan_action_or_none(
        EvilDict(action="blocked")) is None
    # Shadow spelling is the same field/word, read true.
    assert plan_action_or_none(
        {"ａｃｔｉｏｎ": "ｂｌｏｃｋｅｄ"}) == "blocked"
    with pytest.raises(RuntimeError):
        plan = {"action": "blocked", "ａｃｔｉｏｎ": "estimate"}
        assert plan_action_or_none(plan) is None
        raise RuntimeError("conflict refused")


def test_neg_zero_and_finite_exact():
    for value in (economy_money_or_none(-0.0),
                  cache_ratio_or_none(-0.0),
                  finite_number_or_none(-0.0)):
        assert value == 0.0
        assert math.copysign(1.0, value) > 0
    assert finite_number_or_none(10 ** 400) is None

    class EvilInt(int):
        def __float__(self):
            raise AssertionError("evil float ran")

    assert finite_number_or_none(EvilInt(3)) is None
    judged = price_verdict_or_none({
        "ｕｎｋｎｏｗｎ": False,
        "ｐｒｉｃｉｎｇ＿ｓｔａｔｕｓ": "ｐｒｉｃｅｄ",
        "ｃａｃｈｅ＿ｒｅａｄ": -0.0, "cache_write": 0})
    assert judged["unknown"] is False
    assert math.copysign(1.0, judged["cache_read"]) > 0
    assert price_verdict_or_none({
        "unknown": False, "ｕｎｋｎｏｗｎ": True,
        "pricing_status": "priced",
        "cache_read": 0, "cache_write": 0}) is None


def test_budget_state_and_report_consistency(monkeypatch):
    assert budget_state_or_none(10, 999, {}) is None
    assert budget_state_or_none(10, 0, {"r": 999}) is None
    assert budget_state_or_none(100, 10, {"r": 5}) is not None
    state = _fake_core(monkeypatch)
    state["init"] = {"total": {"status": "ok", "value": 999999}}
    with pytest.raises(RuntimeError):
        economy.BudgetEngine(100)
    state.pop("init")
    budget = economy.BudgetEngine(100)
    budget._consumed = 10.0
    budget._reserved = {"r": 5.0}
    assert budget.usage_report()["remaining"] == 90
    state["report"] = {
        "remaining": {"status": "ok", "value": 999},
        "reserved": {"status": "ok", "value": 999},
        "reserved_count": 1,
        "total": {"status": "ok", "value": 1},
        "consumed": {"status": "ok", "value": 0},
        "blocked": 0.0}
    with pytest.raises(RuntimeError):
        budget.usage_report()
    state["report"] = {
        "remaining": {"status": "ok", "value": 90},
        "reserved": {"status": "ok", "value": 5},
        "reserved_count": 1,
        "total": {"status": "ok", "value": 100},
        "consumed": {"status": "ok", "value": 10},
        "blocked": 0.0, "ｂｌｏｃｋｅｄ": 1.0}
    budget._blocked = True
    with pytest.raises(RuntimeError):
        budget.usage_report()


def test_ledger_usage_verdict_consistency(monkeypatch):
    state = _fake_core(monkeypatch)
    eng = economy.BillingEngine({"m": 1, "n": 2})
    row = {
        "identity": 0, "unknown": False,
        "pricing_status": "unknown", "cost": "999",
        "tokens_in": {"status": "ok", "value": 1},
        "tokens_out": {"status": "ok", "value": 2},
        "tokens_cache_read": {"status": "ok", "value": 0},
        "tokens_cache_write": {"status": "ok", "value": 0},
        "total_tokens": {"status": "ok", "value": 999}}
    state["ledger"] = {
        "models": [row, row], "unknown_identities": [0, 0],
        "model_count": 99, "known_count": 0,
        "total_cost_complete": True, "total_cost": "0",
        "total_tokens": {"status": "ok", "value": 0}}
    with pytest.raises(RuntimeError):
        eng.ledger_report([("m", 10, 10), ("n", 10, 10)])
    # Shadow model spellings are one identity in the ledger.
    good_row = dict(row, pricing_status="priced", cost="1.5",
                    total_tokens={"status": "ok", "value": 3})
    state["ledger"] = {
        "models": [good_row], "unknown_identities": [],
        "model_count": 1, "known_count": 1,
        "total_cost_complete": True, "total_cost": "1.5",
        "total_tokens": {"status": "ok", "value": 3}}
    report = eng.ledger_report([("m", 10, 10), ("ｍ", 10, 10)])
    assert list(report["models"]) == ["m"]
    eng.record_usage("m", 10, 10)
    state["usage"] = {
        "rows": [{"unknown": True,
                  "pricing_status": "priced", "cost": "999"}],
        "unknown_indices": [0, 0], "model_count": 1,
        "known_count": 99, "total_cost_complete": True,
        "total_cost": "0",
        "total_tokens": {"status": "ok", "value": 999}}
    with pytest.raises(RuntimeError):
        eng.usage_report()


def test_execute_consume_failure_and_tampered_agg(monkeypatch):
    _fake_core(monkeypatch)
    budget = economy.BudgetEngine(100)
    eng = economy.EconomyEngine(
        budget, economy.BillingEngine({"m": 1}))
    budget.consume = lambda rid: False
    with pytest.raises(RuntimeError):
        eng.execute("m", 10, 10)
    billing = economy.BillingEngine({"m": 1})
    billing._usage = {"m": {"tokens_in": SECRET}}
    with pytest.raises(RuntimeError):
        billing.record_usage("m", 10, 10)
    billing._usage = {"m": {}}
    # Empty agg judges to zero defaults, records cleanly.
    assert billing.record_usage("m", 10, 10)["cost"] == 1.5

    class EvilInt(int):
        def __float__(self):
            raise AssertionError("evil float ran")

    billing._usage = {}
    with pytest.raises((TypeError, ValueError, RuntimeError)):
        billing.record_usage("m", EvilInt(10), 10)
    assert billing._usage == {}


def test_fact_type_names_and_has_price_shadow(monkeypatch):
    _fake_core(monkeypatch)

    class api_key_SECRETVALUE:
        pass

    assert SECRET not in str(
        economy._num_fact(api_key_SECRETVALUE()))

    class EvilInt(int):
        def __float__(self):
            raise AssertionError("evil float ran")

    assert economy._num_fact(EvilInt(3))["status"] == "other"
    assert economy._float_fact(EvilInt(3))["status"] == "error"
    eng = economy.BillingEngine({"m": 1})
    assert eng.has_price("ｍ") is True
    assert eng.has_price("m\u3164") is False
    assert eng.estimate_cost("ｍ", 10, 10) == 1.5
