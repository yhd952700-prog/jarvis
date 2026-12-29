"""Payload-check-c guards: residual shapes after payload b /
guard a-c. Probe-proven in temp dirs before fixing."""
import time

from src.common.input_guard import (
    ensure_json_serializable, normalize_required_name,
    translate_validation_error, trim_for_error,
    validate_description_field)
from src.common.payload_value import (
    clean_label, is_unsafe_text, secret_key, strict_json_ok)


def test_strict_blank_duplicate_keys_refuse():
    assert not strict_json_ok({"": 1, " ": 2})
    assert not strict_json_ok([{"": 1, "　": 2}])
    assert strict_json_ok({"": 1, "a": 2})
    assert strict_json_ok({"name": "café", "emoji": "👩‍💻"})


def test_labels_single_line_no_injection():
    assert clean_label("字段\n注入日志") == "该字段"
    assert clean_label("a\tb\rc") == "该字段"
    assert clean_label("会话 ID") == "会话 ID"
    msg = translate_validation_error(
        "value_error", "字段", "第一行\n第二行注入")
    assert "\n" not in msg
    assert translate_validation_error(
        "value_error", "字段", "数量不能为负") == "数量不能为负"


def test_secret_key_synonyms_align_redaction():
    for key in ("pwd", "ｐｗｄ", "pass-code", "passphrase",
                "access_key", "accessKey", "encryption_key",
                "signing_key", "otp", "otp_code", "totp",
                "pin", "private", "x-auth", "mnemonic",
                "jwt", "session", "csrf", "approval_id"):
        assert secret_key(key), key
    for key in ("monkey", "has_key", "api_key_id", "name",
                "author", "sort_order"):
        assert not secret_key(key), key


def test_blank_fillers_not_names():
    for ch in ("ㅤ", "ﾠ", "⠀", "ᅟ", "ᅠ", "឴", "឵", "⁥"):
        assert is_unsafe_text("a" + ch + "b"), hex(ord(ch))
    try:
        normalize_required_name("ㅤ", "名称")
    except Exception:
        pass
    else:
        raise AssertionError("filler-only name passed")
    assert normalize_required_name("café 员工", "名称")


def test_trim_dag_and_bytes_bounded():
    shared = ["leaf"]
    for _ in range(5):
        shared = [shared] * 20
    start = time.time()
    out = trim_for_error(shared, max_items=20)
    assert time.time() - start < 10
    assert out
    out = trim_for_error(b"x" * 5_000_000)
    assert len(str(out)) < 500


def test_trim_garbage_prefix_hides_no_real_row():
    data = {f"\u202e{i}": "v" for i in range(8)}
    data["real"] = "shown"
    assert trim_for_error(data).get("real") == "shown"
    items = ["sk-" + "a" * 30] * 8 + ["real"]
    assert "real" in trim_for_error(items)
    assert trim_for_error({"name": "alice"}) == {"name": "alice"}


def test_strict_total_text_capped_and_description_secret():
    assert not strict_json_ok({"a": "x" * 5_000_000})
    try:
        ensure_json_serializable({"a": "x" * 5_000_000}, "metadata")
    except Exception:
        pass
    else:
        raise AssertionError("giant metadata passed")
    ensure_json_serializable({"a": "x" * 1000}, "metadata")
    try:
        validate_description_field(
            "sk-" + "a" * 30, "说明", max_chars=200)
    except Exception:
        pass
    else:
        raise AssertionError("secret description passed")
    assert validate_description_field(
        "password manager 项目说明", "说明", max_chars=200)
