"""metering-check-c guard: shadow fields / consistency."""
import pytest

from src.common import billing_value as bv
from src.cost import metering


def fw(text):
    return "".join(
        chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c
        for c in text)


def test_shadow_cap_status_and_outcome(monkeypatch):
    import src.gateway.a2a as a2a

    monkeypatch.setattr(a2a, "bot_cap_status", lambda bot: {
        fw("capped"): True, fw("warning"): True,
        fw("cap_usd"): 5, fw("cost"): 9,
        fw("cost_complete"): True,
        fw("unknown_models"): ["x-model"],
        fw("usage_ratio"): 1.8})
    monkeypatch.setattr(metering, "_judge", lambda k, p: {
        fw("capped"): True, fw("warning"): True,
        fw("unknown_source"): "status",
        fw("note_kind"): "unpriced"})
    out = metering.cap_fuse_check("bot1")
    assert out["capped"] is True and out["cap_usd"] == 5.0
    assert out["cost"] == 9.0 and out["usage_ratio"] == 1.8
    assert out["unknown_models"] == ["x-model"]
    assert out["cost_complete"] is False  # unknown present
    assert out["note"]


def test_cap_consistency_reconciled(monkeypatch):
    import src.gateway.a2a as a2a

    monkeypatch.setattr(a2a, "bot_cap_status", lambda bot: {
        "capped": False, "warning": False, "cap_usd": 5,
        "cost": 9, "cost_complete": True,
        "unknown_models": [], "usage_ratio": 0.1})
    monkeypatch.setattr(metering, "_judge", lambda k, p: {
        "capped": False, "warning": False,
        "unknown_source": "empty", "note_kind": "empty"})
    out = metering.cap_fuse_check("bot1")
    assert out["capped"] is True  # cost >= cap never uncapped
    assert out["usage_ratio"] == 1.8  # derived, lie dropped
    assert out["warning"] is False

    monkeypatch.setattr(a2a, "bot_cap_status", lambda bot: {
        "capped": False, "warning": False, "cap_usd": 10,
        "cost": 9, "cost_complete": True,
        "unknown_models": [], "usage_ratio": 0.1})
    out = metering.cap_fuse_check("bot1")
    assert out["capped"] is False and out["warning"] is True
    assert out["usage_ratio"] == 0.9


def test_shadow_savings_outcome_and_consistency(monkeypatch):
    monkeypatch.setattr(
        metering, "_estimate", lambda *a: 1.0)
    monkeypatch.setattr(metering, "_judge", lambda k, p: {
        fw("mock"): True, fw("unknown_actual"): True,
        fw("actual_cost"): 1.0, fw("baseline_cost"): 2.0,
        fw("savings"): 99.0, fw("pricing_status"): "priced",
        fw("message_kind"): "unknown"})
    out = metering.savings_estimate(
        tokens_in=10, tokens_out=10,
        actual_model="a-model", baseline_model="b-model")
    assert out["mock"] is True
    assert out["unknown_models"] == ["a-model"]
    assert out["pricing_status"] == "unknown_price"
    assert out["savings"] is None  # unknown never priced diff
    assert out["message"]

    monkeypatch.setattr(metering, "_judge", lambda k, p: {
        "mock": False, "unknown_actual": False,
        "unknown_baseline": False, "actual_cost": 1.0,
        "baseline_cost": 2.0, "savings": 99.0,
        "pricing_status": "priced", "message_kind": "empty"})
    out = metering.savings_estimate(
        tokens_in=10, tokens_out=10,
        actual_model="a-model", baseline_model="b-model")
    assert out["savings"] == 1.0  # derived baseline-actual


def test_shadow_mock_record_and_error_source(monkeypatch):
    monkeypatch.setattr(metering, "_judge", lambda k, p: {
        fw("enabled"): True})
    assert metering.mock_metering_enabled() is True

    with pytest.raises(ValueError, match="boom"):
        metering._raise_selected(
            {fw("error_source"): fw("tin_cmp")},
            {"tin_cmp": ValueError("boom")})

    monkeypatch.setenv(metering.MOCK_ENV, "1")
    seen = []
    import src.gateway.account_usage as au

    monkeypatch.setattr(
        au, "record_usage",
        lambda **kw: seen.append(kw) or True)
    monkeypatch.setattr(
        au, "_default_space_resolver", lambda b: "space1")

    def judge(method, params):
        if method == "record_gate":
            return {"ok": True, "failure": None,
                    fw("prefix_action"): fw("keep"),
                    "error_source": None}
        return {"ok": True, "failure": None,
                "error_source": None,
                fw("tokens_in"): "3", fw("tokens_out"): "4"}

    monkeypatch.setattr(metering, "_judge", judge)
    out = metering.record_mock_usage(
        bot_id="bot1", tokens_in=3, tokens_out=4,
        model="mock:foo")
    assert out["model"] == "mock:foo"  # never double prefix
    assert out["recorded"] is True and len(seen) == 1


def test_shadow_amount_and_conflict_fields():
    assert bv.judged_metering_amount(fw("1.5")) == 1.5
    assert bv.judged_metering_amount("-0.0") == 0.0
    # exact + shadow conflict fails closed, evil keys inert
    assert bv.metering_shadow_fields(
        {"capped": True, fw("capped"): False},
        ("capped",)) is None
    assert bv.metering_shadow_fields(
        {fw("capped"): True}, ("capped",)) == {"capped": True}
