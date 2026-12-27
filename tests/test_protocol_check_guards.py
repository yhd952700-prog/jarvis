"""protocol-check guards: ACP JSON-RPC frame + jcode NDJSON shapes."""
import pytest

from src.ai.tools.acp_driver import MAX_FRAME_BYTES, decode_frame, encode_frame
from src.ai.tools.jcode_tool import judge_outcome, parse_ndjson_events


def test_encode_rejects_oversize_surrogate_and_bad_envelope():
    with pytest.raises(ValueError):
        encode_frame({"jsonrpc": "2.0", "method": "x",
                      "params": {"s": "a" * (MAX_FRAME_BYTES + 1)}})
    with pytest.raises(ValueError):
        encode_frame({"jsonrpc": "2.0", "method": "\ud800"})
    with pytest.raises(ValueError):
        encode_frame({"method": "x"})  # no jsonrpc version
    with pytest.raises(ValueError):
        encode_frame({"jsonrpc": "2.0", "method": {"secret": 1}})
    with pytest.raises(ValueError):
        encode_frame({"jsonrpc": "2.0", "method": "x",
                      "params": {1: "a"}})  # nested non-text key
    ok = encode_frame({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert decode_frame(ok)["method"] == "initialize"
    note = encode_frame({"jsonrpc": "2.0", "method": "ping",
                         "params": [1, "a"]})
    assert decode_frame(note)["params"] == [1, "a"]
    resp = encode_frame({"jsonrpc": "2.0", "id": "a", "result": {"ok": True}})
    assert decode_frame(resp)["result"] == {"ok": True}


def test_decode_rejects_garbage_envelope_shapes():
    assert decode_frame(b'{"jsonrpc":"2.0","method":123,"id":{"s":1}}') is None
    assert decode_frame(b'{"jsonrpc":"2.0","foo":1}') is None
    assert decode_frame(
        b'{"jsonrpc":"2.0","id":1,"result":1,'
        b'"error":{"code":1,"message":"x"}}') is None
    assert decode_frame(b'{"jsonrpc":"2.0","id":1,"error":"boom"}') is None
    assert decode_frame(b'{"jsonrpc":"2.0","method":"x","params":42}') is None
    assert decode_frame(b'{"jsonrpc":"1.0","jsonrpc":"2.0","method":"x"}') is None
    assert decode_frame(b'{"jsonrpc":"2.0","method":"x","id":true}') is None


def test_decode_deep_nesting_fails_closed_not_crash():
    deep = b'{"jsonrpc":"2.0","params":' + b"[" * 100000 + b"]" * 100000 + b"}"
    assert decode_frame(deep) is None


def test_ndjson_only_dict_events_and_no_crash():
    events, unparsed = parse_ndjson_events(
        '123\n"hi"\n[1]\n{"type":"start"}\nnot json')
    assert events == [{"type": "start"}]
    assert "not json" in unparsed
    assert len(unparsed) == 4  # non-dict JSON lines honestly unparsed
    deep = "[" * 100000 + "]" * 100000
    events, unparsed = parse_ndjson_events(deep)
    assert events == [] and len(unparsed) == 1
    events, unparsed = parse_ndjson_events({"secret": 1})
    assert events == [] and len(unparsed) == 1 and "secret" not in unparsed[0]
    huge = '{"s":"' + "a" * (MAX_FRAME_BYTES + 1) + '"}'
    events, unparsed = parse_ndjson_events(huge)
    assert events == [] and len(unparsed) == 1
    assert len(unparsed[0]) <= 4000  # retained line bounded


def test_judge_outcome_garbage_never_fake_success_or_rides():
    ok, err = judge_outcome(
        0, "", "", [{"type": "error", "message": {"secret": "sk-x"}}])
    assert ok is False and "sk-x" not in (err or "")
    assert judge_outcome(0, "", "", "error")[0] is False
    assert judge_outcome(0, "", "", {"type": "error"})[0] is False
    ok, err = judge_outcome(1, "", {"secret": "sk-y"}, [])
    assert ok is False and "sk-y" not in (err or "")
    assert judge_outcome(True, "", "", [])[0] is False
    assert judge_outcome("0", "", "", [])[0] is False
    assert judge_outcome(0, "", "", [{"type": "done"}]) == (True, None)
    ok, err = judge_outcome(0, "", "", [{"error": "boom"}])
    assert ok is False and err == "boom"


def test_judge_error_text_bounded_and_typed():
    ok, err = judge_outcome(0, "", "", [{"type": "error", "message": 42}])
    assert ok is False and err  # non-text message still a failure, no crash


def test_build_argv_garbage_shapes_rejected():
    from src.ai.tools.jcode_tool import build_argv
    with pytest.raises(ValueError):
        build_argv("jcode", provider=None, model=None, prompt="hi")
    with pytest.raises(ValueError):
        build_argv("jcode", provider="deepseek", model=None,
                   prompt={"secret": 1})
    with pytest.raises(ValueError):
        build_argv({"secret": 1}, provider="deepseek", model=None,
                   prompt="hi")
    argv = build_argv("jcode", provider="deepseek", model=None,
                      prompt="hi", json_events="false")
    assert "--ndjson" not in argv  # only true True enables ndjson
    argv = build_argv("jcode", provider="deepseek", model=None, prompt="hi")
    assert "--ndjson" in argv and argv[-1] == "hi"
