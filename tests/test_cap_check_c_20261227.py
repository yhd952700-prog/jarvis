"""cap-check-c: shadow/invisible cap identity must not bypass caps."""
import math

from src.common.console_value import balance_cfg_or_empty, provider_or_none
from src.common.key_value import (
    judged_allowed_models,
    judged_config_id,
    judged_dynamic_cap,
    judged_key_reason,
    judged_key_status,
    judged_spend_cap,
)
from src.common.limit_value import (
    judged_header_int,
    judged_rate_limit,
    judged_rate_window,
    token_limit_or_none,
)


def test_config_and_model_shadow_identity_is_canonical():
    assert judged_config_id("ｋｅｙ１") == "key1"
    assert judged_config_id("key\u00a01") == judged_config_id("key  1") == "key 1"
    assert judged_config_id("café-1") == "café-1"
    assert judged_allowed_models(["gpt-x", "ｇｐｔ－ｘ"]) == ["gpt-x"]


def test_homoglyph_filler_punct_secret_identities_refused():
    for bad in ("k\u0435y1", "key\u31641", "key\ufdd01", "---",
                "sk-|" + "a" * 30):
        assert judged_config_id(bad) is None, bad
    assert judged_allowed_models(["gpt\u3164x"]) is None
    assert judged_allowed_models(["---"]) is None


def test_status_shadow_reads_true_and_reason_secret_refused():
    assert judged_key_status("ｒｅｖｏｋｅｄ") == "revoked"
    assert judged_key_status("revoked\u3164") is None
    assert judged_key_reason("sk-" + "a" * 30) is None
    assert judged_key_reason("ok\u202eevil") is None
    assert judged_key_reason("达上限停用") == "达上限停用"


def test_cap_negative_zero_normalised():
    cap = judged_spend_cap("-0.0")
    assert cap == 0.0 and math.copysign(1, cap) == 1


def test_balance_shadow_field_reads_true_conflict_invalid():
    assert balance_cfg_or_empty({"ｓｐｅｎｄ＿ｃａｐ": 5.0}) == {
        "spend_cap": 5.0}
    conflict = balance_cfg_or_empty(
        {"spend_cap": 5.0, "ｓｐｅｎｄ＿ｃａｐ": 9.0})
    assert conflict.get("spend_cap") == "invalid"
    assert provider_or_none("ｏｐｅｎａｉ") == "openai"


def test_dynamic_cap_exact_and_state_vocab():
    assert judged_dynamic_cap((2, "warning")) == (2, "warning")
    assert judged_dynamic_cap((3, "ｈａｒｄ＿ｓｔｏｐ")) == (3, "hard_stop")

    class EvilInt(int):
        def __float__(self):
            raise AssertionError("hook ran")

    assert judged_dynamic_cap((EvilInt(3), "ok")) is None
    assert judged_dynamic_cap((3, "sk-" + "a" * 30)) is None
    assert judged_dynamic_cap((3, {"x": 1})) is None


def test_limit_evil_and_giant_shapes_fail_closed():
    class EvilInt(int):
        def __float__(self):
            raise AssertionError("hook ran")

    assert judged_rate_limit(EvilInt(3)) is None
    assert judged_rate_window(EvilInt(3)) is None
    assert judged_header_int(EvilInt(3)) == 0
    assert judged_header_int(10 ** 400) == 0
    assert token_limit_or_none("9" * 5000) is None
    assert token_limit_or_none(EvilInt(3)) is None


def test_shadow_revoked_row_blocks_canonical_id(tmp_path):
    from src.ai.key_limits import KeyLimitStore

    store = KeyLimitStore(str(tmp_path / "k.db"))
    store.set_limits("ｋｅｙ１", allowed_models=["ｇｐｔ－ｘ"],
                     spend_cap=1.0)
    store.set_status("key1", "revoked")
    assert store.get("key1")["status"] == "revoked"
    assert store.get("ｋｅｙ１")["config_id"] == "key1"
