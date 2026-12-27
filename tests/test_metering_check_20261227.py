"""metering-check 20261227 guard: metering write/read faces fail closed.

Bool/float/huge tokens must not write mock usage, a tampered
gate/tokens verdict must not write, cap-fuse status garbage
must not ride (secret/NaN/"false" capped), and a tampered
error_source must not echo. Savings/billing judged faces
are not redone.
"""
import pytest

from src.cost import metering


@pytest.fixture()
def writes(monkeypatch):
    monkeypatch.setenv(metering.MOCK_ENV, "1")
    seen = []
    import src.gateway.account_usage as au
    monkeypatch.setattr(au, "record_usage",
                        lambda **kw: seen.append(kw) or True)
    monkeypatch.setattr(au, "_default_space_resolver", lambda b: "s1")

    def judge(method, params):
        if method == "record_gate":
            return {"ok": True, "failure": None,
                    "prefix_action": "prepend", "error_source": None}
        if method == "record_tokens":
            return {"ok": True, "failure": None, "error_source": None,
                    "tokens_in": params["tin_int"]["value"],
                    "tokens_out": params["tout_int"]["value"]}
        if method == "cap_fuse":
            return {"ok": True, "failure": None, "error_source": None,
                    "capped": params["capped"]["truthy"],
                    "warning": params["warning"]["truthy"],
                    "unknown_source": "status"
                    if params["unknown_models"]["truthy"] else "empty",
                    "note_kind": "empty"
                    if params["cost_complete_again"]["truthy"]
                    else "unpriced"}
        if method == "savings":
            return {"ok": True, "failure": None, "error_source": None,
                    "mock": False, "unknown_actual": False,
                    "unknown_baseline": False, "actual_cost": "1",
                    "baseline_cost": "2", "savings": "1",
                    "pricing_status": {"api_key": "SECRET"},
                    "message_kind": "empty"}
        return {"ok": True, "failure": None, "error_source": None}

    monkeypatch.setattr(metering, "_judge", judge)
    return seen


def test_record_garbage_tokens_zero_write(writes):
    for tokens in (True, 1.9, 10 ** 18, "5", {"api_key": "SECRET"},
                   float("nan")):
        with pytest.raises(ValueError):
            metering.record_mock_usage(bot_id="b1", tokens_in=tokens,
                                       tokens_out=0)
    assert writes == []
    ok = metering.record_mock_usage(bot_id="b1", tokens_in=5,
                                    tokens_out=2)
    assert ok["recorded"] is True and ok["tokens_in"] == 5
    assert writes[0]["model"] == "mock:mock-provider"


def test_record_tampered_verdict_zero_write(writes, monkeypatch):
    real = metering._judge

    def bad_failure(method, params):
        out = real(method, params)
        if method == "record_gate":
            out = {**out, "failure": "weird-unknown"}
        return out

    monkeypatch.setattr(metering, "_judge", bad_failure)
    with pytest.raises(RuntimeError):
        metering.record_mock_usage(bot_id="b1", tokens_in=5,
                                   tokens_out=5)

    def bad_tokens(method, params):
        out = real(method, params)
        if method == "record_tokens":
            out = {**out, "tokens_in": -999, "tokens_out": 10 ** 18}
        return out

    monkeypatch.setattr(metering, "_judge", bad_tokens)
    with pytest.raises(RuntimeError):
        metering.record_mock_usage(bot_id="b1", tokens_in=5,
                                   tokens_out=5)

    def container_tokens(method, params):
        out = real(method, params)
        if method == "record_tokens":
            out = {**out, "tokens_in": {"api_key": "SECRET"},
                   "tokens_out": True}
        return out

    monkeypatch.setattr(metering, "_judge", container_tokens)
    with pytest.raises(RuntimeError):
        metering.record_mock_usage(bot_id="b1", tokens_in=5,
                                   tokens_out=5)
    assert writes == []


def test_cap_fuse_tampered_status_no_ride(writes, monkeypatch):
    import src.gateway.a2a as a2a
    monkeypatch.setattr(a2a, "bot_cap_status", lambda bot: {
        "capped": "false", "warning": 2,
        "cap_usd": {"api_key": "SECRET"}, "cost": float("nan"),
        "cost_complete": "false", "unknown_models": "evil-model",
        "usage_ratio": float("inf")})
    out = metering.cap_fuse_check("b1")
    assert out["capped"] is False and out["warning"] is False
    assert out["cap_usd"] is None and out["cost"] is None
    assert out["cost_complete"] is False
    assert out["unknown_models"] == []
    assert out["usage_ratio"] is None
    assert "SECRET" not in repr(out)
    # Real status still reads through.
    monkeypatch.setattr(a2a, "bot_cap_status", lambda bot: {
        "capped": True, "warning": False, "cap_usd": 5.0,
        "cost": 9.0, "cost_complete": True,
        "unknown_models": ["mystery"], "usage_ratio": 1.8})
    out = metering.cap_fuse_check("b1")
    assert out["capped"] is True and out["cost"] == 9.0
    assert out["unknown_models"] == ["mystery"]
    assert out["usage_ratio"] == 1.8 and out["note"] == ""


def test_cap_fuse_garbage_bot_zero_touch(writes, monkeypatch):
    import src.gateway.a2a as a2a
    touched = []
    monkeypatch.setattr(a2a, "bot_cap_status",
                        lambda bot: touched.append(bot) or {})
    for bot in ({"api_key": "SECRET"}, "x" * 100000, "a\nb", ""):
        with pytest.raises(ValueError):
            metering.cap_fuse_check(bot)
    assert touched == []


def test_error_source_and_pricing_status_no_echo(writes):
    for source in ({"api_key": "SECRET"}, "SECRET-source"):
        with pytest.raises(RuntimeError) as err:
            metering._raise_selected({"error_source": source}, {})
        assert "SECRET" not in str(err.value)
    out = metering.savings_estimate(
        tokens_in=10, tokens_out=0, actual_model="a",
        baseline_model="b", price_table={"a": 1.0, "b": 2.0})
    assert out["pricing_status"] == "unknown_price"
    assert "SECRET" not in repr(out)
