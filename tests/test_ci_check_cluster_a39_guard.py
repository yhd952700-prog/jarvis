"""check a39: sibling garbage params (field/name/token/keys/rows/max_bytes)
must read each face's garbage form, never crash out of the judgement face."""
import decimal

from src.common.economy_value import verdict_field, _CONFLICT, _MISSING
from src.common.experience_value import judged_field, next_id
from src.common.ledger_value import drill_field_or_none
from src.common.meta_value import meta_redact
from src.common.prune_value import read_bounded_json_dict
from src.common.release_value import judged_checklist

GARBAGE = [None, 123, 1.5, 1j, b"x", [], {}, True, decimal.Decimal("NaN"),
           float("inf"), float("nan")]


def test_garbage_sibling_params_read_garbage_form():
    for g in GARBAGE:
        assert verdict_field({"action": "x"}, g) is _CONFLICT
        assert judged_field(g, "abc") is None
        assert drill_field_or_none(g, "abc") is None
        assert meta_redact("hello token", g) == "hello token"
        assert read_bounded_json_dict("/nonexistent", g) is None
        assert judged_checklist({"a": True}, g) == []
    assert judged_checklist({"a": True}, ["a", [], None, 123]) == \
        [True, False, False, False]
    assert next_id(iter([5]), 123) == 5
    assert next_id(iter([5]), [1, "x", {"id": [1]}, {"id": "2"}]) == 5
    assert next_id(iter([2]), [{"id": 2}, {"id": 3}]) == 4


def test_benign_sibling_params_unchanged():
    assert verdict_field({"action": "go"}, "action") == "go"
    assert verdict_field({"action": "go"}, "missing") is _MISSING
    assert judged_field("key", " abc ") == "abc"
    assert drill_field_or_none("nope", "abc") is None
    assert meta_redact("a SECRET b", "SECRET") == "a ***REDACTED*** b"
    assert meta_redact("abc", "") == "abc"
    assert judged_checklist({"a": True, "b": 1}, ["a", "b"]) == [True, False]
    assert next_id(iter([9]), [{"id": 1}]) == 9
