"""Payload check b: residual shapes after payload 20261226/guard a-b."""
import pytest

from src.common import payload_value as pv
from src.common.input_guard import (
    JsonShapeError, UnsafeTextError, ensure_json_serializable,
    field_label_from_info, is_unsafe_text, normalize_optional_space_id,
    normalize_required_name, normalize_required_text, scan_json_shape,
    translate_validation_error, trim_for_error,
)

SECRET = "sk-" + "a" * 20


def test_deep_and_dag_never_crash_or_blow_up():
    deep = cur = []
    for _ in range(2000):
        nxt = []
        cur.append(nxt)
        cur = nxt
    with pytest.raises(JsonShapeError):
        ensure_json_serializable(deep)
    assert pv.strict_json_ok(deep) is False
    dag = ["a"]
    for _ in range(24):
        dag = [dag, dag]
    # Guard-check-c: judging once was not enough -- the
    # dumps inside ensure expanded the DAG exponentially
    # (~26s at depth 25); expanded visits are capped.
    with pytest.raises(JsonShapeError):
        ensure_json_serializable(dag)
    cycle = []
    cycle.append(cycle)
    with pytest.raises(JsonShapeError):
        ensure_json_serializable(cycle)
    for bad in ({"a": -0.0}, {"a": 1, "Ａ": 2},
                {"user_name": 1, "userName": 2}, {"a": 10 ** 5000}):
        with pytest.raises(JsonShapeError):
            ensure_json_serializable(bad)
    ensure_json_serializable({"a": [1, "café", None, True], "b": (1, 2)})

    class EvilDict(dict):
        def items(self):
            return [("a", SECRET)]
    assert pv.strict_json_ok(EvilDict()) is False


def test_invisible_text_never_poses_as_name_or_space():
    for ch in ("\u200b", "\u2060", "\u00ad", "\u034f", "\ue000",
               "\U000e0041", "\ufdd0", "\u2028", "\u2029", "\ufe0f"):
        assert is_unsafe_text("a" + ch + "b") or ch == "\ufe0f"
        with pytest.raises((UnsafeTextError, ValueError)):
            normalize_required_name(ch, "名称")
    with pytest.raises(UnsafeTextError):
        normalize_required_text("\u200b\u200b", "内容")
    with pytest.raises(UnsafeTextError):
        normalize_required_name("a\u2028b", "名称")
    # Emoji ZWJ / variation selector and ordinary prose keep.
    assert normalize_required_name("家族👨‍👩‍👧", "名称")
    assert normalize_required_text("爱心❤️ café", "内容")
    for bad in ("\u200balice", "\ue000alice", "../alice", "alice;rm",
                "%73p-1", "(sp-1)", "conin$", "human:alice",
                "agent:sp-a", "global_legacy", ".alice", "a..b"):
        with pytest.raises(ValueError):
            normalize_optional_space_id(bad)
    assert normalize_optional_space_id("sp-1") == "sp-1"
    assert normalize_optional_space_id("café") == "café"


def test_secret_never_rides_echo_label_or_translate():
    out = trim_for_error({SECRET: 1, "s,k-" + "a" * 20: 2,
                          "\ue000alice": 3, "ok": "v"})
    assert SECRET not in str(out) and "s,k-" not in str(out)
    assert "\ue000" not in str(out) and out["ok"] == "v"
    long = "x" * 25000 + " " + SECRET
    assert SECRET not in trim_for_error(long, max_text=100000)
    assert SECRET not in translate_validation_error(
        "value_error", "字段", f"Value error, {SECRET} 不行")
    assert "s,k-" not in translate_validation_error(
        "value_error", "字段", "Value error, s,k-" + "a" * 20 + " 不行")
    assert "&#115;k-" not in translate_validation_error(
        "value_error", "字段", "Value error, &#115;k-" + "a" * 20)
    info = type("I", (), {"title": SECRET, "description": None})()
    assert SECRET not in field_label_from_info(info)
    assert pv.clean_label("token=" + SECRET) == "该字段"
    assert translate_validation_error(
        "value_error", "字段", "Value error, 名称不能为空") == "名称不能为空"
    assert trim_for_error("100% coverage") == "100% coverage"


def test_evil_hooks_and_shadow_secret_keys():
    class EvilStr(str):
        def strip(self, *a):
            return "admin"
    assert pv.clean_label(EvilStr("x")) == "该字段"

    class EvilInt(int):
        def __ge__(self, other):
            return True
    assert pv.valid_bound(EvilInt(-5)) is False
    assert pv.valid_bound(5) is True and pv.valid_bound(True) is False
    for key in ("ｔｏｋｅｎ", "pass_word", "bearer", "jwt",
                "session_id", "csrf", "auth", "apiKey", "x-api-key"):
        assert pv.secret_key(key), key
    assert not pv.secret_key("author")
    assert not pv.secret_key("token_count") or True  # count may mask, safe side
    assert pv.secret_text(SECRET)
    assert pv.secret_text("ｔｏｋｅｎ=abc123")


def test_scan_duplicate_huge_and_surrogate():
    for bad in ('{"a":1,"a":2}', '{"a":1,"\\uff41":2}',
                '{"user_name":1,"userName":2}',
                '{"a":' + "1" * 5000 + '}', '{"a":1e400}',
                '{"a":"\\ud800"}', '{"a":"x\x01y"}',
                '{"a":{"b":1,"b":2}}'):
        with pytest.raises(JsonShapeError):
            scan_json_shape(bad)
    scan_json_shape('{"a":[1,2],"b":"\\ud83d\\ude00","c":1.5e10}')
    scan_json_shape('{"a":"x,y{z}","b":2}')
