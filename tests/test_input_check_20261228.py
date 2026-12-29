"""Input-check guards (2026-12-28): scan_json_shape residual shapes.

Probe-proven before fix: a fullwidth/Arabic-Indic digit value
hung scan_json_shape forever (str.isdigit true, ASCII token
scan zero-advance), comma-less containers bypassed the element
cap and duplicate-key check, field_label_from_info let a
newline title ride error labels past clean_label, and tiny
underflow numbers (1e-9999) were refused as oversized.
"""
import pytest

from src.common.input_guard import (
    JsonShapeError,
    field_label_from_info,
    scan_json_shape,
    translate_validation_error,
)


def test_comma_less_containers_hit_element_cap():
    with pytest.raises(JsonShapeError):
        scan_json_shape("[" + " ".join(["1"] * 40000) + "]")
    with pytest.raises(JsonShapeError):
        scan_json_shape(
            "{" + " ".join(f'"k{i}":{i}' for i in range(40000)) + "}")


def test_duplicate_key_without_comma_refused():
    with pytest.raises(JsonShapeError):
        scan_json_shape('{"a":1 "a":2}')
    # Legit shapes keep passing.
    scan_json_shape('{"a":{"a":1},"b":[1,2,{"c":true}],"d":null}')
    scan_json_shape('[1,[2,[3]],"x",-1.5e3]')


def test_field_label_newline_title_never_rides():
    class Info:
        title = "字段名\n第二行"
        description = "正常字段（说明）"

    assert field_label_from_info(Info()) == "正常字段"

    class Info2:
        title = "字段名\t制表"
        description = None

    assert "\t" not in field_label_from_info(Info2(), "备用字段")
    assert field_label_from_info(Info2(), "备用字段") == "备用字段"


def test_underflow_numbers_not_oversized():
    scan_json_shape("1e-9999")
    scan_json_shape("0." + "0" * 5000 + "1")
    with pytest.raises(JsonShapeError):
        scan_json_shape("1e9999")
    with pytest.raises(JsonShapeError):
        scan_json_shape("9" * 5000)


def test_value_error_tab_never_rides():
    message = translate_validation_error(
        "value_error", "字段", "Value error, 甲\t乙")
    assert "\t" not in message


def test_unicode_digit_value_never_hangs():
    # Invalid JSON for loads to refuse; the pre-parse scan
    # must terminate (fullwidth / Arabic-Indic / superscript).
    scan_json_shape('{"a":５}')
    scan_json_shape("[٥]")
    scan_json_shape("[²]")
