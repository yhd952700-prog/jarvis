"""Transform residual shadow/invisible/consistency guard (b)."""
import math

from src.common.transform_value import (
    transform_aggregations_or_none,
    transform_bool_or_none,
    transform_enum_or_none,
    transform_field_names_or_none,
    transform_field_or_none,
    transform_key_or_none,
    transform_mapping_or_none,
    transform_number_or_none,
    transform_records_or_none,
    transform_scalar_text_or_none,
)


def test_field_shadow_shapes():
    assert transform_field_or_none("ｎａｍｅ") == "name"
    assert transform_field_or_none("nаme") is None  # Cyrillic а
    assert transform_field_or_none("!!!") is None
    assert transform_field_or_none("café") == "café"
    assert transform_field_or_none("★") == "★"
    assert transform_field_names_or_none(["name", "ｎａｍｅ"]) == ["name"]


def test_enum_bool_number_shadow_reads_true_value():
    assert transform_enum_or_none("ｅｑ", {"eq", "ne"}) == "eq"
    assert transform_bool_or_none("ｔｒｕｅ") is True
    assert transform_number_or_none("１．５") == 1.5


def test_neg_zero_and_giant_numbers():
    assert math.copysign(1, transform_number_or_none(-0.0)) == 1
    assert transform_scalar_text_or_none(-0.0) == "0.0"
    assert transform_number_or_none(10 ** 400) is None
    assert transform_scalar_text_or_none(10 ** 5000) is None
    # Typed key shape (transform-check-c): True/1/1.0 distinct.
    assert transform_key_or_none(-0.0) == ("float", 0.0)


def test_shadow_duplicate_mapping_and_aggregations_rejected():
    assert transform_mapping_or_none({"name": "a", "ｎａｍｅ": "b"}) is None
    assert transform_aggregations_or_none(
        {"x": ("a", sum), "ｘ": ("b", sum)}) is None
    assert transform_mapping_or_none({"name": "a"}) == {"name": "a"}


def test_evil_subclass_hooks_never_run():
    ran = []

    class EvilInt(int):
        def __float__(self):
            ran.append(1)
            return 1.0

    class EvilStr(str):
        pass

    class EvilDict(dict):
        pass

    assert transform_number_or_none(EvilInt(3)) is None
    assert transform_key_or_none(EvilStr("x")) is None
    assert transform_records_or_none([EvilDict(a=1), {"b": 2}]) == [{"b": 2}]
    assert ran == []
