import os
import tempfile

import pytest

from src.common.guard_value import guard_path_or_none, guard_url_or_none
from src.common.input_guard import (
    JsonShapeError, UnsafeTextError, body_model_from_field,
    ensure_json_serializable, field_label_from_info,
    normalize_optional_space_id, normalize_required_name,
    normalize_required_text, reject_unsafe_text, scan_json_shape,
    translate_validation_error, trim_for_error,
    validate_description_field, validate_name_field)
from src.common.path_guard import resolve_guarded


class EvilStr(str):
    def strip(self, *a, **k):
        raise RuntimeError("hook-secret")
    def __len__(self):
        raise RuntimeError("hook-secret")
    def __iter__(self):
        raise RuntimeError("hook-secret")


class EvilDict(dict):
    def items(self):
        raise RuntimeError("hook-secret")


class EvilList(list):
    def __iter__(self):
        raise RuntimeError("hook-secret")


def test_guard_path_url_shadow_and_control_refused():
    for bad in ("\u00a0/etc/passwd", "a\u202eb", "a\x01b", " f.txt", "f.txt\u00a0"):
        assert guard_path_or_none(bad) is None
    assert guard_path_or_none("dir/f.txt") == "dir/f.txt"
    for bad in ("\u00a0https://b.example", "https://b\u202e.example",
                "https://b .example", "https://b.example\u00a0"):
        assert guard_url_or_none(bad) is None
    assert guard_url_or_none("https://b.example/x") == \
        "https://b.example/x"
    with tempfile.TemporaryDirectory() as d:
        root = os.path.join(d, "root")
        os.mkdir(root)
        for bad in ("\u00a0f.txt", "a\u202eb.txt", "a\x01b.txt"):
            with pytest.raises(Exception):
                resolve_guarded(bad, root)


def test_input_guard_evil_subclasses_never_run_hooks():
    with pytest.raises(JsonShapeError):
        scan_json_shape(EvilStr('{"a":1}'))
    with pytest.raises(JsonShapeError):
        ensure_json_serializable(EvilDict(a=1))
    with pytest.raises(JsonShapeError):
        ensure_json_serializable({"a": EvilList([1])})
    with pytest.raises(JsonShapeError):
        ensure_json_serializable(10 ** 5000)
    for fn in (lambda: reject_unsafe_text(EvilStr("hi"), "字段"),
               lambda: normalize_required_text(EvilStr("hi"), "字段"),
               lambda: normalize_required_name(EvilStr("hi"), "字段"),
               lambda: validate_name_field(EvilStr("hi"), "名称",
                                           max_chars=10),
               lambda: validate_description_field(EvilStr("hi"), "说明",
                                                  max_chars=10),
               lambda: normalize_optional_space_id(EvilStr("s1"))):
        with pytest.raises((UnsafeTextError, ValueError)):
            fn()
    assert trim_for_error(EvilStr("hi")) == "…"
    assert trim_for_error(EvilDict(a=1)) == "…"
    assert trim_for_error(EvilList([1])) == "…"
    assert "hook" not in str(field_label_from_info(
        type("I", (), {"title": EvilStr("标题"),
                       "description": None})()))
    assert "hook" not in translate_validation_error(
        "value_error", "字段", EvilStr("Value error, hi"))

    class Boom:
        @property
        def field_info(self):
            raise RuntimeError("hook-secret")
    assert body_model_from_field(Boom()) is None


def test_trim_split_shadow_secret_and_numeric_shapes():
    assert trim_for_error("s,k-1234567890abcdef") == "***"
    assert trim_for_error("&#115;k-1234567890abcdef") == "***"
    out = trim_for_error({"ａｐｉ＿ｋｅｙ": "hunter2secretvalue",
                          "ok": "v"})
    assert "hunter2" not in str(out) and out["ok"] == "v"
    assert trim_for_error(float("inf")) == "…"
    assert trim_for_error(float("-inf")) == "…"
    assert trim_for_error(-0.0) == 0.0
    assert "…" in trim_for_error(10 ** 100000)
    assert trim_for_error("100% coverage") == "100% coverage"


def test_scan_total_elements_bounded():
    payload = "[" + ",".join(
        "[" + ",".join(["1"] * 30000) + "]" for _ in range(40)) + "]"
    with pytest.raises(JsonShapeError):
        scan_json_shape(payload)
    scan_json_shape('{"a":[1,2,3]}')
