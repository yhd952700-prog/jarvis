"""billing-check-d: shadow/invisible/consistency residuals.

Fullwidth space was a second Space identity and reserved/
punctuation/filler spaces rode; a shadow ``failure`` field
hid a disabled gate behind ok=True and evil keys ran eq
hooks; separator-split secrets and filler/noncharacter text
rode refusal/params; shadow method/pricing/flag/token
spellings hid true values; -0.0 amounts read garbage while
params -0.0/1e308 rode; garbage model prefixes hid real
unknown models.
"""
import pytest

from src.common import billing_value as bv

SECRET = "sk-" + "a" * 24
SPLIT = "sk-|" + "a" * 24


def test_space_one_identity():
    assert bv.judged_billing_space("ｓｐａｃｅ１") == "space1"
    assert bv.judged_billing_space("space1") == "space1"
    assert bv.judged_billing_space("global_legacy") == "global_legacy"
    assert bv.judged_billing_space(
        "ｇｌｏｂａｌ_ｌｅｇａｃｙ") == "global_legacy"
    assert bv.judged_billing_space("role:admin") is None
    assert bv.judged_billing_space("!!!") is None
    assert bv.judged_billing_space("sp\u2800") is None
    assert bv.judged_billing_space("sp ace") is None
    assert bv.judged_billing_space("café-space") == "café-space"


def test_gate_shadow_fields_and_vocab():
    assert bv.metering_gate_failure(
        {"ｆａｉｌｕｒｅ": "disabled", "ok": True}) == "disabled"
    assert bv.metering_gate_failure(
        {"failure": "ｄｉｓａｂｌｅｄ"}) == "disabled"
    assert bv.metering_gate_failure({"ｏｋ": True}) is None
    with pytest.raises(RuntimeError):
        bv.metering_gate_failure(
            {"failure": "disabled", "ｆａｉｌｕｒｅ": None,
             "ok": True})

    class EvilKey(str):
        def __eq__(self, other):
            raise AssertionError("eq hook ran")

        def __hash__(self):
            return hash("failure")

    assert bv.metering_gate_failure(
        {EvilKey("failure"): "disabled", "ok": True}) == "disabled"


def test_split_secret_and_invisible_text():
    assert bv.billing_refusal_text(SPLIT) == ""
    assert bv.billing_refusal_text("ok\u2800") == ""
    assert bv.billing_refusal_text("ok\ufdd0") == ""
    assert bv.billing_refusal_text("plain refusal") == "plain refusal"
    params = bv.judged_billing_params(
        {"x": SPLIT, "k\u2800": 1, "note": "ok\ufdd0", "ok": 1})
    assert SPLIT not in repr(params)
    assert params == {"ok": 1}
    parts = bv.billing_error_parts(
        {"name": "E", "message": SPLIT}, "billing")
    assert SPLIT not in repr(parts)


def test_shadow_vocab_reads_true():
    assert bv.judged_billing_method(
        "ｐｒｉｃｅ", ("price",)) == "price"
    assert bv.judged_billing_method(
        "evil", ("price",)) is None
    assert bv.judged_pricing_status("ｐｒｉｃｅｄ") == "priced"
    assert bv.judged_pricing_status("garbage") == "unknown_price"
    assert bv.judged_metering_flag("ｔｒｕｅ") is True
    assert bv.judged_metering_flag("ｆａｌｓｅ") is False
    assert bv.judged_metering_verdict_tokens("１２３") == 123


def test_amount_and_params_consistency():
    assert bv.judged_metering_amount(-0.0) == 0.0
    assert repr(bv.judged_metering_amount(-0.0)) == "0.0"
    assert bv.judged_metering_ratio(-0.0) == 0.0
    params = bv.judged_billing_params(
        {"v": -0.0, "w": 1e308, "items": [-0.0, 1e308, 2.5]})
    assert repr(params["v"]) == "0.0"
    assert "w" not in params
    assert params["items"] == [0.0, 2.5]


def test_models_garbage_prefix_and_shadow_dup():
    assert bv.judged_metering_models(
        [None] * 100 + ["real-model"]) == ["real-model"]
    assert bv.judged_metering_models(
        ["gpt-5", "ｇｐｔ-５"]) == ["gpt-5"]
    assert len(bv.judged_metering_models(
        [f"m{i}" for i in range(200)])) == 100
