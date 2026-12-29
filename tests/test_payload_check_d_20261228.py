"""Payload-check-d guards (2026-12-28): residual shapes.

Probe-proven: LRM/RLM and interlinear-annotation format
glyphs rode names/labels/strict keys beside the bare
spelling; newline/tab/CR dict keys rode strict/ensure/
scan/echo as log injection while labels were already
single-line; variant-colon secret labels rode clean_label
and translated messages; invisible-only descriptions
(ZWJ/VS/combining) stored while name/text refused them;
scan keys with bidi/filler passed while strict refused.
"""
import pytest

from src.common.input_guard import (
    JsonShapeError, ensure_json_serializable,
    normalize_required_name, scan_json_shape,
    translate_validation_error, trim_for_error,
    validate_description_field)
from src.common.payload_value import (
    clean_label, is_unsafe_text, secret_text, strict_json_ok)

_FORMAT = ("\u200e", "\u200f", "\ufff9", "\ufffa", "\ufffb")


def test_format_glyphs_unsafe_everywhere():
    for ch in _FORMAT:
        bad = f"alice{ch}bob"
        assert is_unsafe_text(bad)
        assert not strict_json_ok({bad: 1})
        assert not strict_json_ok({"a": bad})
        assert clean_label(bad) == "该字段"
        with pytest.raises(Exception):
            normalize_required_name(bad, "名称")
        with pytest.raises(JsonShapeError):
            scan_json_shape('{"' + bad + '":1}')
    # Emoji ZWJ/VS and ordinary prose keep.
    assert not is_unsafe_text("👨\u200d👩\u200d👧 family")
    assert normalize_required_name("Team Alpha", "名称")


def test_dict_key_single_line():
    for key in ("a\nb", "a\tb", "a\rb"):
        assert not strict_json_ok({key: 1})
        with pytest.raises(JsonShapeError):
            ensure_json_serializable({key: 1})
        with pytest.raises(JsonShapeError):
            scan_json_shape(
                '{"' + key.replace("\n", "\\n")
                .replace("\t", "\\t").replace("\r", "\\r")
                + '":1}')
        echoed = trim_for_error({key: "v", "real": 3})
        assert key not in echoed
        assert echoed.get("real") == 3
    # Newline inside a value is free text and keeps.
    assert strict_json_ok({"a": "line1\nline2"})
    scan_json_shape('{"a":"line1\\nline2"}')


def test_scan_key_unsafe_aligns_strict():
    for key in ("a\u202eb", "\u2800", "a\u200bb"):
        assert not strict_json_ok({key: 1})
        with pytest.raises(JsonShapeError):
            scan_json_shape('{"' + key + '":1}')
    scan_json_shape('{"&#97;":1,"b":2}')
    scan_json_shape('{"a":"x,y{z}","b":2}')


def test_variant_colon_secret_label():
    for sep in ("∶", "˸", "꞉", "⦂", "："):
        bad = f"token{sep}abcdef"
        assert secret_text(bad)
        assert clean_label(bad) == "该字段"
        assert translate_validation_error(
            "value_error", "字段", bad) != bad
    assert not secret_text("password manager")
    assert clean_label("项目名称") == "项目名称"


def test_invisible_only_description_refused():
    for bad in ("\u200d", "\ufe0f", "\u200d\ufe0f", "\u0301",
                " \u200d "):
        with pytest.raises(Exception):
            validate_description_field(bad, "说明", max_chars=100)
    # Empty/whitespace optional description and prose keep.
    assert validate_description_field("", "说明", max_chars=100) == ""
    assert validate_description_field(
        "  ", "说明", max_chars=100) == "  "
    assert validate_description_field(
        "项目说明 👨\u200d👩\u200d👧", "说明", max_chars=100)
