"""Cost metering judgement sole authority is the TS core (162A)."""
from __future__ import annotations

import pytest

from src.cost import metering
from src.dual_engine import cost_metering_judgement as contract


def test_mock_gate_and_savings_judged_by_ts_core(monkeypatch):
    monkeypatch.delenv(metering.MOCK_ENV, raising=False)
    assert metering.mock_metering_enabled() is False
    monkeypatch.setenv(metering.MOCK_ENV, " 1 ")
    assert metering.mock_metering_enabled() is True
    with pytest.raises(ValueError, match="token 数不能为负"):
        metering.record_mock_usage(bot_id="b", tokens_in=-1, tokens_out=0)
    result = metering.savings_estimate(
        tokens_in=1000, tokens_out=1000, actual_model="cheap",
        baseline_model="pricey",
        price_table={"cheap": 0.001, "pricey": 0.01})
    assert result["pricing_status"] == "priced"
    assert result["savings"] == round(
        result["baseline_cost"] - result["actual_cost"], 6)
    unknown = metering.savings_estimate(
        tokens_in=1, tokens_out=1, actual_model="mock:x",
        baseline_model="nope", price_table={})
    assert unknown["pricing_status"] == "unknown_price"
    assert unknown["mock"] is True
    assert unknown["unknown_models"] == ["mock:x", "nope"]


def test_cap_fuse_note_judged_by_ts_core(monkeypatch):
    import src.gateway.a2a as a2a

    monkeypatch.setattr(a2a, "bot_cap_status", lambda bot_id: {
        "capped": 1, "warning": 0, "cap_usd": 5.0, "cost": 6.0,
        "cost_complete": False, "unknown_models": None,
        "usage_ratio": 1.2})
    result = metering.cap_fuse_check("bot-1")
    assert result["capped"] is True
    assert result["warning"] is False
    assert result["unknown_models"] == []
    assert "未定价模型" in result["note"]


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        metering.mock_metering_enabled()
