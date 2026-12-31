"""protocol-check-c: shadow/invisible/consistency residual shapes."""
from src.common.protocol_value import (
    clean_json_value, decode_jsonrpc_frame, jsonrpc_envelope_or_none,
    parse_ndjson_event_lines)
import pytest


def test_envelope_shadow_fields_one_identity():
    ok = jsonrpc_envelope_or_none(
        {"ｊsonrpc": "２.０", "ｍethod": "ｐｉｎｇ", "ｉd": "１２３"})
    assert ok == {"jsonrpc": "2.0", "method": "ping", "id": "123"}
    # exact+shadow conflict never fakes a second method/result
    assert jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "method": "ping", "ｍethod": "evil",
         "id": 1}) is None
    assert jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "id": 1, "result": 1,
         "ｅｒror": {"code": -1, "message": "x"}}) is None
    assert decode_jsonrpc_frame(
        '{"jsonrpc":"2.0","method":"ping","ｍethod":"evil","id":1}'
        .encode()) is None
    err = jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "id": 1,
         "error": {"ｃode": -32600, "ｍessage": "bad"}})
    assert err["error"] == {"code": -32600, "message": "bad"}


def test_method_and_id_garbage_refused():
    for method in ("pіng", " ping ", "\u00a0ping\u00a0", "!!!",
                   "pin g", "a" * 300):
        assert jsonrpc_envelope_or_none(
            {"jsonrpc": "2.0", "method": method, "id": 1}) is None, method
    for bad_id in ("a\u202eb", "", "  ", 10**30, -(10**30)):
        assert jsonrpc_envelope_or_none(
            {"jsonrpc": "2.0", "method": "ping",
             "id": bad_id}) is None, bad_id
    ok = jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "method": "session/prompt", "id": "café-1",
         "params": {"中文": "★"}})
    assert ok["method"] == "session/prompt" and ok["id"] == "café-1"


def test_error_shape_bounded():
    for error in ({"code": 10**30, "message": "x"},
                  {"code": -32600, "message": "  "},
                  {"code": -32600, "message": "x" * 5000}):
        assert jsonrpc_envelope_or_none(
            {"jsonrpc": "2.0", "id": 1, "error": error}) is None


def test_clean_shadow_duplicate_and_invisible_keys():
    with pytest.raises(ValueError):
        clean_json_value({"a": 1, "ａ": 2})
    with pytest.raises(ValueError):
        clean_json_value({"a\u202eb": 1})
    assert clean_json_value({"café": {"中文": "★"}}) == \
        {"café": {"中文": "★"}}


class EvilStr(str):
    def splitlines(self, *a, **k):
        raise AssertionError("hook")


def test_ndjson_evil_bounded_and_clean_retained():
    events, unparsed = parse_ndjson_event_lines(EvilStr('{"a":1}'))
    assert events == [] and unparsed == ["<non-text output>"]
    events, unparsed = parse_ndjson_event_lines(
        "bad\u202eline api_key=sk-secretvalue123456789")
    assert events == [] and "\u202e" not in unparsed[0]
    assert "sk-secretvalue123456789" not in unparsed[0]
    events, unparsed = parse_ndjson_event_lines(
        "\n".join('{"a":%d}' % i for i in range(20000)))
    assert len(events) <= 10000
    events, unparsed = parse_ndjson_event_lines(
        "\n".join("garbage%d" % i for i in range(20000)))
    assert len(unparsed) <= 1001
    events, unparsed = parse_ndjson_event_lines('{"a":1,"ａ":2}')
    assert events == [] and len(unparsed) == 1
