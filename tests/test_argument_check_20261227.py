"""Argument-check guards: tool-call arguments wire/accumulate and
schema-guided arg coercion shapes fail closed (2026-12-27)."""
from src.ai.providers import (
    _accumulate_tool_call_delta, _messages_wire, _tools_wire)
from src.integrations.hermes.arg_coercion import coerce_tool_args

SECRET = "sk-SECRET123"
SCHEMA = {"properties": {
    "n": {"type": "integer"}, "b": {"type": "boolean"},
    "arr": {"type": "array", "items": {"type": "integer"}},
    "o": {"type": "object", "properties": {"x": {"type": "integer"}}}}}


class EvilStr(str):
    def __str__(self):
        raise RuntimeError(SECRET)

    def strip(self, *a):
        raise RuntimeError(SECRET)

    def lower(self):
        raise RuntimeError(SECRET)


class EvilDict(dict):
    def get(self, k, d=None):
        raise RuntimeError(SECRET)

    def items(self):
        raise RuntimeError(SECRET)


def test_accumulate_garbage_shapes_fail_closed():
    store = {}
    _accumulate_tool_call_delta(store, [
        {"index": 0, "id": "a", "function": "x"},
        {"index": 1, "id": "b", "function": [1]},
        {"index": 2, "id": {"k": SECRET}, "function": {
            "name": {"k": SECRET}, "arguments": {"api_key": SECRET}}},
        {"index": 3, "id": "d", "function": {
            "name": "f", "arguments": EvilStr("{}")}},
        EvilDict(index=4),
        "junk", 42, None,
    ])
    assert SECRET not in repr(store)
    assert store[2] == {"id": "", "name": "", "arguments": ""}
    assert store[3]["arguments"] == ""
    _accumulate_tool_call_delta(store, "abc")
    _accumulate_tool_call_delta(store, {"index": 0})
    assert SECRET not in repr(store)


def test_accumulate_bounds_slots_and_arguments():
    store = {}
    _accumulate_tool_call_delta(store, [
        {"index": i, "id": "a", "function": {
            "name": "f", "arguments": "x"}}
        for i in range(5000)])
    assert len(store) <= 64
    store = {}
    _accumulate_tool_call_delta(store, [
        {"index": 0, "id": "a", "function": {
            "name": "f" * 5000, "arguments": "x" * 2_000_000}}])
    assert len(store[0]["name"]) <= 256
    assert len(store[0]["arguments"]) <= 262144
    # Legit fragments still accumulate verbatim.
    store = {}
    _accumulate_tool_call_delta(store, [
        {"index": 0, "id": "call_1", "function": {
            "name": "look", "arguments": '{"q":'}},
        {"index": 0, "function": {"name": "up", "arguments": ' "x"}'}},
    ])
    assert store[0] == {"id": "call_1", "name": "lookup",
                        "arguments": '{"q": "x"}'}


def test_messages_wire_garbage_arguments_no_crash_no_secret():
    msgs = _messages_wire([
        {"role": "assistant", "tool_calls": [
            {"id": {"k": SECRET}, "name": {"k": SECRET},
             "arguments": {"api_key": SECRET, "q": 1}},
            {"id": "c2", "name": "f", "arguments": {"x": {1, 2}}},
            {"id": "c3", "name": "f", "arguments": "x" * 2_000_000},
        ]},
        {"role": "assistant", "content": "hi", "tool_calls": "abc"},
        EvilDict(role="user", content="hi"),
        "junk",
    ])
    assert SECRET not in repr(msgs)
    calls = msgs[0]["tool_calls"]
    assert calls[0]["id"] == "" and calls[0]["function"]["name"] == ""
    assert calls[0]["function"]["arguments"] == '{"q": 1}'
    assert calls[1]["function"]["arguments"] in ("{}", '{"x": null}')
    assert len(calls[2]["function"]["arguments"]) <= 262144
    many = _messages_wire([{"tool_calls": [
        {"id": str(i), "name": "f", "arguments": "{}"}
        for i in range(5000)]}])
    assert len(many[0]["tool_calls"]) <= 64


def test_tools_wire_garbage_no_secret_bounded():
    wire = _tools_wire([
        {"name": {"k": SECRET}, "description": {"k": SECRET},
         "parameters": {"api_key": SECRET}},
        {"name": "lookup", "description": "d",
         "parameters": {"type": "object",
                        "properties": {"api_key": {"type": "string"}}}},
        EvilDict(name="evil"),
        "junk",
    ])
    assert SECRET not in repr(wire)
    assert [w["function"]["name"] for w in wire] == ["lookup"]
    # A declared api_key *property* is a schema, not a secret value.
    assert wire[0]["function"]["parameters"]["properties"] == {
        "api_key": {"type": "string"}}
    assert _tools_wire("abc") == []
    assert len(_tools_wire(
        [{"name": f"t{i}"} for i in range(5000)])) <= 256


def test_coerce_evil_shapes_no_crash_no_secret():
    assert coerce_tool_args(SCHEMA, {"n": EvilStr("42")})["n"] != 42
    out = coerce_tool_args(EvilDict(properties={}), {"n": "42"})
    assert out == {"n": "42"}
    out = coerce_tool_args(SCHEMA, EvilDict(n="42"))
    assert SECRET not in repr(out)
    out = coerce_tool_args(SCHEMA, {("k", SECRET): "42", "n": "42"})
    assert out == {"n": 42}
    # Legit repair unchanged.
    assert coerce_tool_args(SCHEMA, {"n": "42", "b": "false",
                                     "arr": '["1"]'}) == {
        "n": 42, "b": False, "arr": [1]}


def test_coerce_deep_json_string_not_repaired():
    deep = "[" * 5000 + "]" * 5000
    out = coerce_tool_args(SCHEMA, {"arr": deep})
    # Kept as the original string (wrapped scalar rule) or plain
    # string: never a 5000-deep structure for later dumps to crash on.
    assert out["arr"] in (deep, [deep])
