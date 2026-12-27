"""codec-check 20261227 guard: base64 authority + text-decode adapter."""
import binascii

import pytest

from src.common.base64_codec import b64_decode, b64_decode_urlsafe, b64_encode
from src.dual_engine import text_decode_judgement as m

S = "SECRETXYZ"


def test_b64_garbage_never_stringified():
    for bad in (None, 1234, {"api_key": S}, [S], True):
        with pytest.raises(binascii.Error):
            b64_decode(bad)
        with pytest.raises(binascii.Error):
            b64_decode_urlsafe(bad)
    with pytest.raises(binascii.Error):
        b64_decode("a\u00a0Gk=")  # unicode whitespace not stripped
    with pytest.raises(binascii.Error):
        b64_decode(b"aGk=\xff")
    assert b64_decode(" aGk=\n") == b"hi"
    assert b64_decode(b"aGk=") == b"hi"
    assert b64_decode_urlsafe("aGk") == b"hi"
    assert b64_encode(b"hi") == "aGk="
    with pytest.raises((TypeError, binascii.Error)):
        b64_encode("hi")
    with pytest.raises((TypeError, binascii.Error)):
        b64_encode({"api_key": S})


def test_adapter_envelope_params_error_judged():
    assert m.envelope_space_id({"api_key": S}) == "global_legacy"
    with pytest.raises(m.TextDecodeContractError):
        m.build_request(["x"], "global_legacy", {})
    req = m.build_request("text_decode", "global_legacy",
                          {"phase": "empty", "api_key": S})
    assert "api_key" not in req["params"]
    with pytest.raises(m.TextDecodeContractError):
        m.build_request("text_decode", "global_legacy", "abc")
    with pytest.raises(m.TextDecodeContractError) as ei:
        m.unwrap_response("x")
    assert S not in str(ei.value)
    with pytest.raises(m.TextDecodeContractError) as ei:
        m.unwrap_response({"ok": False, "error": {
            "name": {"api_key": S}, "message": {"api_key": S}}})
    assert S not in str(ei.value)


def _client(result):
    return m.TextDecodeClient(lambda req: {"ok": True, "result": result})


def test_verdict_backfill_judged():
    params = {"phase": "empty", "empty": False, "error_source": None}
    with pytest.raises(m.TextDecodeContractError):
        _client({"action": "return_empty"}).call(
            "text_decode", "global_legacy", params)
    with pytest.raises(m.TextDecodeContractError):
        _client({"action": "next_bom", "api_key": S}).call(
            "text_decode", "global_legacy", params)
    with pytest.raises(m.TextDecodeContractError):
        _client({"action": "zzz"}).call(
            "text_decode", "global_legacy", params)
    with pytest.raises(m.TextDecodeContractError):
        _client(["x"]).call("text_decode", "global_legacy", params)
    ok = _client({"action": "next_bom"}).call(
        "text_decode", "global_legacy", params)
    assert ok == {"action": "next_bom"}
    # decode phase: failed decode must not return_text
    p2 = {"phase": "utf8", "ok": False, "error_kind": "unicode",
          "error_source": "utf8"}
    with pytest.raises(m.TextDecodeContractError):
        _client({"action": "return_text"}).call(
            "text_decode", "global_legacy", p2)
    assert _client({"action": "next_detect_gate"}).call(
        "text_decode", "global_legacy", p2) == {
            "action": "next_detect_gate"}


def test_transport_sidecar_neutral():
    def boom(req):
        raise RuntimeError(S)
    with pytest.raises(Exception) as ei:
        m.TextDecodeClient(boom).call("text_decode", "global_legacy", {})
    assert S not in str(ei.value)

    class Side:
        def call(self, *a, **k):
            return {"no_outcome": 1}
    with pytest.raises(Exception) as ei:
        m.sidecar_transport(Side())(
            {"method": "text_decode", "space_id": "global_legacy",
             "params": {"phase": "empty", "empty": True,
                        "error_source": None}})
    assert S not in str(ei.value)

    class Side2:
        def call(self, *a, **k):
            raise RuntimeError(S)
    with pytest.raises(Exception) as ei:
        m.sidecar_transport(Side2())(
            {"method": "text_decode", "space_id": "global_legacy",
             "params": {}})
    assert S not in str(ei.value)
