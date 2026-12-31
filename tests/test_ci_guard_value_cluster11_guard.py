"""Nested evil-subclass elements must fail closed, never crash.

Top-level exact-type guards (clusters a6-a12) left one hole: an
exact list/dict whose *elements* are str/dict/int subclasses with
raising hooks crashed judgement faces (bool/eq/repr/items/get).
"""
import pytest

from src.common.airtable_value import airtable_fields_or_raise
from src.common.callback_value import webhook_payload_text_or_none
from src.common.cancel_value import op_ids
from src.common.chunking_value import paged_input_or_raise
from src.common.draft_value import clean_extra_metadata
from src.common.ledger_value import ledger_account_ids_or_none
from src.common.log_value import log_tail_parts_or_none
from src.common.planner_value import present_keys_or_none
from src.common.sandbox_value import str_list
from src.common.threshold_value import threshold_rows_or_none


class _Boom(Exception):
    pass


class _EvilStr(str):
    def __eq__(self, other):
        raise _Boom

    def __hash__(self):
        raise _Boom

    def __repr__(self):
        raise _Boom

    def __str__(self):
        raise _Boom

    def __bool__(self):
        raise _Boom


class _EvilDict(dict):
    def get(self, *args):
        raise _Boom

    def items(self):
        raise _Boom

    def keys(self):
        raise _Boom

    def __iter__(self):
        raise _Boom

    def __repr__(self):
        raise _Boom


def test_nested_evil_elements_fail_closed():
    assert threshold_rows_or_none([_EvilDict(a=1)]) is None
    assert str_list([_EvilStr("alice")]) == []
    assert op_ids([_EvilStr("op1")]) == []
    assert ledger_account_ids_or_none([_EvilStr("acct1")]) == []
    assert log_tail_parts_or_none([_EvilStr("a")]) is None
    assert present_keys_or_none({"a": _EvilStr("x")}) == ["a"]
    assert clean_extra_metadata({"a": _EvilDict(b=1)}) == {}
    assert webhook_payload_text_or_none({"a": _EvilDict(b=1)}) is None
    with pytest.raises(ValueError):
        airtable_fields_or_raise({"a": _EvilDict(b=1)})
    with pytest.raises(ValueError):
        paged_input_or_raise([_EvilStr("alice")])


def test_benign_nested_values_preserved():
    assert threshold_rows_or_none([{"a": 1}]) == [{"a": 1}]
    assert str_list(["a", "b"]) == ["a", "b"]
    assert op_ids(["op1", "op1", "op2"]) == ["op1", "op2"]
    assert ledger_account_ids_or_none(["acct1", ""]) == ["acct1", ""]
    assert log_tail_parts_or_none(["a", "b"]) == ["a", "b"]
    assert present_keys_or_none(
        {"a": 0, "b": "", "c": None, "d": []}) == ["a"]
    assert clean_extra_metadata({"a": 1, "b": "x"}) == {"a": 1, "b": "x"}
    assert webhook_payload_text_or_none({"a": [1, "x"]}) == \
        '{"a": [1, "x"]}'
    assert airtable_fields_or_raise({"name": "alice"}) == \
        {"name": "alice"}
    assert paged_input_or_raise([(1, "hello")]) == [(1, "hello")]
