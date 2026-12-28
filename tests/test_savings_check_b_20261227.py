"""savings-check-b guards: shadow/invisible/consistency shapes."""
import math

from src.common.savings_value import judged_savings, savings_fact_or_none


class EvilStr(str):
    def __eq__(self, other):
        raise AssertionError("evil eq ran")
    __hash__ = str.__hash__


def test_shadow_kind_nan_inf_not_bypassed():
    assert savings_fact_or_none({"kind": "ｎａｎ", "value": 5}) is None
    assert savings_fact_or_none({"kind": "inf​", "value": 5}) is None
    assert savings_fact_or_none({"kind": "-ｉｎｆ", "value": 5}) is None


def test_shadow_fields_read_true_value():
    assert savings_fact_or_none(
        {"kind": "finite", "ｖａｌｕｅ": 5}) == 5.0
    got = savings_fact_or_none(
        {"kind": "finite", "value": 0, "ｎｅｇ_ｚｅｒｏ": True})
    assert got == 0 and math.copysign(1.0, got) < 0
    # exact + shadow conflict fails closed
    assert savings_fact_or_none(
        {"kind": "finite", "value": 5, "ｖａｌｕｅ": 6}) is None


def test_fact_consistency():
    # neg_zero cannot override a nonzero value
    assert savings_fact_or_none(
        {"kind": "finite", "value": 5, "neg_zero": True}) is None
    # garbage / missing kind is not a finite verdict
    assert savings_fact_or_none({"kind": "banana", "value": 5}) is None
    assert savings_fact_or_none({"value": 5}) is None
    # unknown keys do not ride
    assert savings_fact_or_none(
        {"kind": "finite", "value": 5, "extra": 1}) is None
    assert savings_fact_or_none(
        {"kind": "finite", "value": 5, "neg_zero": False}) == 5.0


def test_evil_key_and_value_hooks_not_run():
    assert savings_fact_or_none(
        {EvilStr("kind"): "nan", "value": 5}) is None
    assert judged_savings(EvilStr("5")) is None


def test_canonical_decimal_string_only():
    assert judged_savings("１２３") is None
    assert judged_savings("١٢٣") is None
    assert judged_savings("123") == 123.0
    assert judged_savings("-2.5e2") == -250.0
