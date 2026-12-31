"""metering-check-b guard: residual exact/secret shapes."""

from src.common import billing_value as bv
from src.cost import metering


def test_surrogate_identity_space_refused():
    assert bv.judged_billing_identity("bot\ud800") is None
    assert bv.judged_billing_identity("model\udfff") is None
    assert bv.judged_billing_space("sp\ud800") is None
    assert bv.judged_billing_identity("bot-1") == "bot-1"
    assert bv.judged_metering_models(["m\ud800", "ok"]) == ["ok"]


def test_refusal_error_bidi_surrogate_neutral():
    assert bv.billing_refusal_text("x\u202ey") == ""
    assert bv.billing_refusal_text("x\ud800") == ""
    assert bv.billing_refusal_text("plain") == "plain"

    class EvilInt(int):
        def __lt__(self, other):
            return False

    assert bv.billing_refusal_text("hello", EvilInt(2)) == ""
    assert bv.billing_refusal_text("hello", True) == ""
    parts = bv.billing_error_parts(
        {"name": "E\u202e", "message": "m\u202e",
         "reason": "r\ud800", "params": {"x": "a\ud800"}},
        "cost metering")
    assert "\u202e" not in parts["name"] + parts["message"]
    assert parts["reason"] is None
    assert parts["params"] == {}


def test_params_bidi_surrogate_dropped():
    params = bv.judged_billing_params(
        {"x": "a\ud800", "y": "b\u202e", "z": ["c\ud800", "ok"],
         "keep": "fine", "n": 3})
    assert params == {"z": ["ok"], "keep": "fine", "n": 3}


def test_record_evil_ok_and_space(monkeypatch):
    monkeypatch.setenv(metering.MOCK_ENV, "1")
    seen = []
    import src.gateway.account_usage as au

    class EvilBool:
        def __bool__(self):
            raise AssertionError("evil bool ran")

    monkeypatch.setattr(
        au, "record_usage",
        lambda **kw: seen.append(kw) or EvilBool())
    monkeypatch.setattr(
        au, "_default_space_resolver",
        lambda b: {"api_key": "SECRET"})

    def judge(method, params):
        if method == "record_gate":
            return {"ok": True, "failure": None,
                    "prefix_action": "prepend",
                    "error_source": None}
        return {"ok": True, "failure": None,
                "error_source": None,
                "tokens_in": params["tin_int"]["value"],
                "tokens_out": params["tout_int"]["value"]}

    monkeypatch.setattr(metering, "_judge", judge)
    out = metering.record_mock_usage(
        bot_id="b1", tokens_in=5, tokens_out=2)
    assert out["recorded"] is False
    assert seen[0]["space_id"] == "global_legacy"
    # True still records; judged space passes through.
    monkeypatch.setattr(
        au, "record_usage",
        lambda **kw: seen.append(kw) or True)
    monkeypatch.setattr(
        au, "_default_space_resolver", lambda b: "s1")
    out = metering.record_mock_usage(
        bot_id="b1", tokens_in=5, tokens_out=2)
    assert out["recorded"] is True
    assert seen[1]["space_id"] == "s1"
