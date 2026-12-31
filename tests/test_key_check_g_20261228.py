"""key-check-g guards: residual shadow/crash shapes (2026-12-28)."""
from src.common.key_value import (
    judged_allowed_models, judged_config_id, judged_dynamic_cap,
    judged_key_reason, judged_period_days, judged_spend_cap)


def test_period_canonical_ascii_no_crash():
    assert judged_period_days("²") is None
    assert judged_period_days("٣٠") is None
    assert judged_period_days("３０") is None
    assert judged_period_days("+30") is None
    assert judged_period_days("030") is None
    assert judged_period_days("30") == 30
    assert judged_period_days(30) == 30


def test_cap_canonical_ascii_decimal():
    assert judged_spend_cap("５") is None
    assert judged_spend_cap("٥") is None
    assert judged_spend_cap("+5") is None
    assert judged_spend_cap(".5") is None
    assert judged_spend_cap("5.") is None
    assert judged_spend_cap("1e3") is None
    assert judged_spend_cap("5.50") == 5.5
    assert judged_spend_cap(5) == 5.0
    assert judged_spend_cap("-0.0") == 0.0


def test_config_encoded_ads_shadow_identity():
    assert judged_config_id("agent%3Aalice") is None
    assert judged_config_id("%61lice") is None
    assert judged_config_id("alice%2fbob") is None
    assert judged_config_id("alice:ads") is None
    assert judged_config_id("alice::$DATA") is None
    assert judged_config_id("llama3:8b") == "llama3:8b"
    assert judged_config_id("café") == "café"


def test_models_case_shadow_duplicate():
    assert judged_allowed_models(["GPT-4", "gpt-4"]) == ["GPT-4"]
    assert judged_allowed_models(["gpt-4", "claude-y"]) == [
        "gpt-4", "claude-y"]


def test_reason_split_secret_shadow_glyph():
    assert judged_key_reason("s.k-" + "a" * 20) is None
    assert judged_key_reason("bad\ue000reason") is None
    assert judged_key_reason("́lead") is None
    assert judged_key_reason("额度已用完") == "额度已用完"


def test_dynamic_cap_bounded_nonnegative():
    assert judged_dynamic_cap((-5, "ok")) is None
    assert judged_dynamic_cap((10 ** 30, "ok")) is None
    assert judged_dynamic_cap((0, "ok")) == (0, "ok")
    assert judged_dynamic_cap((5, "ok")) == (5, "ok")
