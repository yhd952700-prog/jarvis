"""Limit-check 2026-12-26: stored invalid limits fail closed.

登记: docs/LIMIT-CHECK-20261226.md
"""
import math

import pytest


def test_owner_invalid_cap_fails_closed_even_when_cost_incomplete(monkeypatch):
    from src.gateway import a3s

    monkeypatch.setattr(
        a3s, "load_state",
        lambda: {"owner_cap": {"cap_usd": float("nan"), "owner": "hughes"}})
    monkeypatch.setattr(
        a3s, "owner_monthly_cost",
        lambda owner, month=None: {
            "owner": owner, "month": "2026-12", "cost": None,
            "cost_complete": False, "unknown_models": ["mystery"],
            "calls": 1, "tokens_in": 0, "tokens_out": 0, "note": ""})
    result = a3s._owner_cap_evaluation("hughes")
    assert result["capped"] is True
    assert a3s.owner_cap_allows_call("hughes")["allowed"] is False


def test_cap_setters_return_normalised_value(monkeypatch):
    from src.gateway import a2a, a3s

    state = {}
    monkeypatch.setattr(a3s, "load_state", lambda: state)
    monkeypatch.setattr(a3s, "save_state", lambda s: None)
    out = a3s.set_owner_monthly_cap("5.50", owner="hughes", is_root=True)
    assert out["cap_usd"] == 5.5
    assert state["owner_cap"]["cap_usd"] == 5.5

    state2 = {}
    monkeypatch.setattr(a2a, "load_state", lambda: state2)
    monkeypatch.setattr(a2a, "save_state", lambda s: None)
    out2 = a2a.set_monthly_cap("bot-1", "7", owner="hughes")
    assert out2["cap_usd"] == 7.0
    assert state2["caps"]["bot-1"]["cap_usd"] == 7.0


def test_routine_invalid_stored_limit_fails_closed(tmp_path, monkeypatch):
    from src.tasks import routines
    from src.tasks.routines import RoutineStore, routine_spend

    monkeypatch.setattr(
        routines, "_routine_cost_price_per_1k", lambda: None)
    store = RoutineStore(str(tmp_path / "routines.db"))
    for bad in (float("inf"), -1.0, "garbage", True):
        view = routine_spend(
            store, {"routine_id": "r1", "cost_limit": bad,
                    "cost_period": "day"})
        assert view["exceeded"] is True, bad
        assert "上限" in view["note"]


def test_monthly_token_limit_strict_int():
    from src.workbench.advanced_config import (
        AdvancedConfigError, validate_advanced_config)

    for bad in (True, 1.5, float("inf"), float("nan"), -1, 10 ** 13):
        with pytest.raises(AdvancedConfigError):
            validate_advanced_config(
                {"budget": {"monthly_token_limit": bad}},
                department="增长")
    cfg = validate_advanced_config(
        {"budget": {"monthly_token_limit": 100000}}, department="增长")
    assert cfg["budget"]["monthly_token_limit"] == 100000
    assert not math.isnan(cfg["budget"]["monthly_token_limit"])
