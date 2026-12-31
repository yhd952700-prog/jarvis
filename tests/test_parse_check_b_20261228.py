"""parse-check-b 20261228 guards: parse residual new shapes.

Probe-proved defects: shadow-digit length_str crashed the verdict
judgement (superscript/circled digits pass isdigit, int() raises)
while fullwidth/Arabic digits and leading zeros read as canonical
lengths; an evil str subclass verdict action (__eq__ always True)
rode into the judged verdict; shadow duplicate fact keys beside
exact params rode into the IPC request; parse_result_ok accepted
shadow duplicate keys, bidi/PUA/secret-shaped keys, -0.0 and
unbounded total text (100 x 1M chars from a 1M-capped input);
parse_json_object accepted shadow duplicate keys and -0.0;
parse_exact_text_or_none crashed on a garbage limit.
"""
from __future__ import annotations

import pytest

from src.common.parse_value import (
    parse_exact_text_or_none,
    parse_result_ok,
    parse_verdict_or_none,
)
from src.common.validator_value import parse_json_object
from src.dual_engine.llm_json_judgement import (
    LlmJsonClient,
    LlmJsonContractError,
    build_request,
)

SECRET = "sk-" + "a" * 24
FACTS = {"isinstance_error": False, "is_str": True,
         "strip_error": False, "strip_empty": False}


class _EvilStr(str):
    def __eq__(self, other):  # noqa: D105
        return True

    def __hash__(self):
        return str.__hash__(self)


def test_length_str_canonical_ascii_only():
    for bad in ("²", "①②", "１２３", "١٢٣", "012", "00", "+12",
                "1_000", " 12", "12\n", ""):
        assert parse_verdict_or_none(
            "length_gate",
            {"length_error": False, "length_str": bad},
            {"action": "probe_strip"}) is None, bad
    assert parse_verdict_or_none(
        "length_gate", {"length_error": False, "length_str": "0"},
        {"action": "probe_strip"}) == {"action": "probe_strip"}
    assert parse_verdict_or_none(
        "length_gate",
        {"length_error": False, "length_str": "1000001"},
        {"action": "raise_too_long",
         "message": "模型输出过长，拒绝修复解析"}) is not None
    # Client face: shadow length never crashes, fails closed.
    def transport(req):
        return {"ok": True, "result": {"action": "probe_strip"}}

    with pytest.raises(LlmJsonContractError):
        LlmJsonClient(transport).call(
            "length_gate", "global_legacy",
            {"length_error": False, "length_str": "²"})


def test_evil_verdict_and_fact_shapes_refused():
    judged = parse_verdict_or_none(
        "input_gate", FACTS, {"action": _EvilStr("whatever")})
    assert judged is None
    assert parse_verdict_or_none(
        "opener_find",
        {"opener_index": 0, "find_error": False,
         "eq_error": False, "index_is_minus_one": True},
        {"action": "opener", "opener": _EvilStr("x"),
         "opener_index": 0}) is None
    # Evil/non-bool staged facts never silently read as absent.
    assert parse_verdict_or_none(
        "input_gate", {**FACTS, "isinstance_error": 1},
        {"action": "probe_length"}) is None
    assert parse_verdict_or_none(
        "input_gate", {**FACTS, "strip_empty": "false"},
        {"action": "probe_length"}) is None
    # Canonical verdict still crosses exact.
    assert parse_verdict_or_none(
        "input_gate", FACTS, {"action": "probe_length"}) == {
            "action": "probe_length"}


def test_shadow_duplicate_fact_keys_refused():
    assert parse_verdict_or_none(
        "input_gate", {**FACTS, "ｉｓ＿ｓｔｒ": False},
        {"action": "probe_length"}) is None
    assert parse_verdict_or_none(
        "input_gate", {**FACTS, "isStr": False},
        {"action": "probe_length"}) is None
    with pytest.raises(LlmJsonContractError):
        build_request("input_gate", "global_legacy",
                      {**FACTS, "is-str": False})


def test_result_ok_key_and_total_shapes():
    assert not parse_result_ok({"a": 1, "Ａ": 2})
    assert not parse_result_ok({"a": {"b": 1, "Ｂ": 2}})
    assert not parse_result_ok({"user_name": 1, "userName": 2})
    assert not parse_result_ok({"a\u202eb": 1})
    assert not parse_result_ok({"a\ue000b": 1})
    assert not parse_result_ok({SECRET: 1})
    assert not parse_result_ok({"a": -0.0})
    assert not parse_result_ok(["x" * 1_000_000] * 5)
    assert parse_result_ok({"user_name": "alice", "café": 1,
                            "a": [1, 2.5, True, None, "x"]})
    assert parse_result_ok(["x" * 1_000_000])


def test_parse_json_object_shadow_and_negzero():
    assert parse_json_object('{"a": 1, "Ａ": 2}') is None
    assert parse_json_object('{"a": -0.0}') is None
    assert parse_json_object('{"a": 1}') == {"a": 1}


def test_exact_text_garbage_limit_fail_closed():
    assert parse_exact_text_or_none("hello", "5") is None  # type: ignore[arg-type]
    assert parse_exact_text_or_none("hello", True) is None  # type: ignore[arg-type]
    assert parse_exact_text_or_none("hello", -1) is None
    assert parse_exact_text_or_none("hello", 5) == "hello"
