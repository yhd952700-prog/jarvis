"""protocol-check-e: unknown fields, null id, edge identity,
invisible keys, text budget, evil bytes, NDJSON scan/retained."""
import pytest

from src.common.protocol_value import (
    clean_json_value, decode_jsonrpc_frame, jsonrpc_envelope_or_none,
    parse_ndjson_event_lines)

SECRET = "sk-" + "1234567890abcdef" * 2


def test_unknown_envelope_and_error_fields_refused():
    assert jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "method": "ping", "id": 1,
         "evil": SECRET}) is None
    assert jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "id": 1,
         "error": {"code": -1, "message": "x", "evil": SECRET}}) is None
    ok = jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "method": "session/prompt", "id": "café-1",
         "params": {"中文": "★"}})
    assert ok["method"] == "session/prompt"


def test_null_id_only_for_error():
    assert jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "id": None, "result": {"ok": True}}) is None
    assert jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "method": "ping", "id": None}) is None
    err = jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "id": None,
         "error": {"code": -32700, "message": "parse error"}})
    assert err["id"] is None
    # notification (no id) and null result with real id keep
    assert jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "method": "ping"}) is not None
    assert jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "id": 1, "result": None}) is not None


def test_method_and_id_edge_encoded_injection_refused():
    for method in (".ping", "(ping)", "ping,", "ping;rm", "../ping",
                   "%70ing", "&#112;ing", "ping:ads.txt", "conin$",
                   "ping..pong", "-ping", "_ping", "session//prompt",
                   "/ping", "ping|cat", "ping?x=1"):
        assert jsonrpc_envelope_or_none(
            {"jsonrpc": "2.0", "method": method, "id": 1}) is None, method
    for bad_id in (".alice", "(alice)", "%61lice", "&#97;lice",
                   "alice,", "alice;bob", "conin$", "a..b", "alice|bob"):
        assert jsonrpc_envelope_or_none(
            {"jsonrpc": "2.0", "method": "ping",
             "id": bad_id}) is None, bad_id
    for method in ("initialize", "session/prompt", "fs/read_text_file",
                   "terminal/create", "café"):
        assert jsonrpc_envelope_or_none(
            {"jsonrpc": "2.0", "method": method, "id": 1}) is not None


def test_invisible_keys_and_total_text_budget():
    for key in ("a\ue000", "a\u0378"):
        with pytest.raises(ValueError):
            clean_json_value({key: 1, "a": 2})
    assert clean_json_value({"café": {"中文": "★"}}) == \
        {"café": {"中文": "★"}}
    # one huge string / many medium strings exceed the frame
    # text budget at judgement, not after a giant dumps
    assert jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "method": "ping", "id": 1,
         "params": {"x": "A" * 1_000_001}}) is None
    assert jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "method": "ping", "id": 1,
         "params": {"x": ["A" * 100_000] * 20}}) is None


class EvilBytes(bytes):
    def __len__(self):
        raise AssertionError("hook")


class EvilBytearray(bytearray):
    def __len__(self):
        raise AssertionError("hook")


def test_decode_evil_bytes_subclass_refused_not_crash():
    frame = b'{"jsonrpc":"2.0","method":"ping","id":1}'
    assert decode_jsonrpc_frame(EvilBytes(frame)) is None
    assert decode_jsonrpc_frame(EvilBytearray(frame)) is None
    assert decode_jsonrpc_frame(frame)["method"] == "ping"
    assert decode_jsonrpc_frame(bytearray(frame))["method"] == "ping"


def test_ndjson_bounded_scan_and_retained_secret():
    # blank prefix counts toward the bounded scan, honestly
    # truncated instead of scanning without bound
    events, unparsed = parse_ndjson_event_lines(
        "\n" * 200_000 + '{"a":1}')
    assert events == [] and "<truncated output>" in unparsed
    # garbage prefix does not hide a later real event within
    # the bounded scan
    events, unparsed = parse_ndjson_event_lines(
        "\n".join(["garbage"] * 20_000 + ['{"real":1}']))
    assert events == [{"real": 1}]
    assert len(unparsed) <= 1001
    # split/encoded secret never rides a retained line
    for line in ("bad s,k-" + "1234567890abcdef" * 2,
                 "bad &#115;k-" + "1234567890abcdef" * 2,
                 "bad %73k-" + "1234567890abcdef" * 2):
        events, unparsed = parse_ndjson_event_lines(line)
        assert events == [] and "1234567890abcdef" not in unparsed[0]
    events, unparsed = parse_ndjson_event_lines("100% coverage & chips")
    assert unparsed == ["100% coverage & chips"]


def test_error_message_control_and_secret_refused():
    for message in ("a\x00b", "a\x1b[31mred", "a\ue000b",
                    "key " + SECRET, "key s,k-" + "1234567890abcdef" * 2):
        assert jsonrpc_envelope_or_none(
            {"jsonrpc": "2.0", "id": 1,
             "error": {"code": -1, "message": message}}) is None, message
    ok = jsonrpc_envelope_or_none(
        {"jsonrpc": "2.0", "id": 1,
         "error": {"code": -1, "message": "line one\nline two"}})
    assert ok is not None
