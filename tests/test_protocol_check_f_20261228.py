"""protocol-check-f: legacy entity identity, encoded duplicate
keys, retained-line terminal escapes, NDJSON line splitting,
giant-int text budget, reserved rpc. methods."""
import json
import time

import pytest

from src.common.protocol_value import (
    clean_json_value, encode_jsonrpc_frame, jsonrpc_envelope_or_none,
    parse_ndjson_event_lines)


def test_legacy_entity_method_and_id_refused():
    for method in ("alice&ampbob", "alice&copybob", "ping&ampx"):
        assert jsonrpc_envelope_or_none(
            {"jsonrpc": "2.0", "method": method, "id": 1}) is None, method
    for bad_id in ("alice&ampbob", "alice&copybob"):
        assert jsonrpc_envelope_or_none(
            {"jsonrpc": "2.0", "method": "ping",
             "id": bad_id}) is None, bad_id
    # bare ampersand prose-shaped ids keep
    assert jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "method": "ping", "id": "AT&T"}) is not None


def test_encoded_duplicate_keys_refused():
    for params in ({"space_id": "a", "space%5fid": "b"},
                   {"space_id": "a", "space&#95;id": "b"},
                   {"a": 1, "%61": 2},
                   {"a": 1, "%2561": 2},
                   {"space_id": "a", "space&lowbar;id": "b"}):
        assert jsonrpc_envelope_or_none(
            {"jsonrpc": "2.0", "method": "ping", "id": 1,
             "params": params}) is None, params
    events, _ = parse_ndjson_event_lines(
        '{"space_id":"a","space%5fid":"b"}')
    assert events == []
    # a lone encoded-looking key and bare percent keep
    assert clean_json_value({"100% coverage": 1}) == {"100% coverage": 1}
    assert clean_json_value({"space%5fid": "b"}) == {"space%5fid": "b"}


def test_retained_line_terminal_escapes_stripped():
    _, unparsed = parse_ndjson_event_lines(
        "garbage \x1b[31mRED\x1b]8;;http://evil\x07link\x07 \x9b31m")
    assert unparsed and "\x1b" not in unparsed[0]
    assert "\x07" not in unparsed[0] and "\x9b" not in unparsed[0]
    assert "RED" in unparsed[0]


def test_ndjson_unicode_line_separators_inside_strings_keep_event():
    for sep in ("\u2028", "\u2029", "\x85", "\x0b", "\x0c"):
        line = json.dumps({"type": "msg", "text": "a" + sep + "b"},
                          ensure_ascii=False)
        events, unparsed = parse_ndjson_event_lines(line + "\n")
        assert events == [{"type": "msg", "text": "a" + sep + "b"}], sep
    # CRLF framing still splits
    events, _ = parse_ndjson_event_lines('{"a":1}\r\n{"b":2}\r\n')
    assert events == [{"a": 1}, {"b": 2}]


def test_giant_ints_count_toward_frame_text_budget():
    frame = {"jsonrpc": "2.0", "method": "ping", "id": 1,
             "params": [10 ** 2400] * 2000}
    start = time.time()
    with pytest.raises(ValueError):
        encode_jsonrpc_frame(frame)
    # judgement refuses before a multi-megabyte dumps
    assert time.time() - start < 0.5
    # ordinary big ints keep
    assert clean_json_value({"n": 10 ** 100}) == {"n": 10 ** 100}


def test_reserved_rpc_method_refused():
    for method in ("rpc.evil", "RPC.evil", "ｒｐｃ.evil", "rpc.discover"):
        assert jsonrpc_envelope_or_none(
            {"jsonrpc": "2.0", "method": method, "id": 1}) is None, method
    assert jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "method": "session/prompt",
         "id": 1}) is not None
