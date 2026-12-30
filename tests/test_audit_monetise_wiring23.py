"""Audit-monetise wiring23: cbor-codec entry.

cbor2 (MIT) single exit src.common.cbor_codec was library-layer
only and its own docstring says the daily entry is still owed;
Hughes cannot click it. Priority useful batch from the 155
countdown (given 3 / restricted 19 / pending 133): paste JSON,
get CBOR as base64; options mode=decode turns base64 CBOR back
into JSON. Invalid input fails closed with 400.
"""
import base64
import json
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_cbor_codec_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "cbor-codec" in tools
    tool = tools["cbor-codec"]
    assert tool["library"] == "cbor2"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 46
    assert tool["frontend_entry"]["example_text"]


def test_cbor_codec_runs_blind_and_fails_closed():
    pytest.importorskip("cbor2")
    from src.common.cbor_codec import cbor_pack, cbor_unpack

    ok = run_tool("cbor-codec", TextToolRunRequest(
        text='{"name": "jarvis", "n": 3, "tags": ["a", "b"]}'))
    raw = base64.b64decode(ok["result"]["base64"])
    assert ok["result"]["bytes"] == len(raw)
    assert cbor_unpack(raw) == {"name": "jarvis", "n": 3,
                                "tags": ["a", "b"]}

    back = run_tool("cbor-codec", TextToolRunRequest(
        text=ok["result"]["base64"], options={"mode": "decode"}))
    assert back["result"]["value"] == {"name": "jarvis", "n": 3,
                                       "tags": ["a", "b"]}

    rng = random.Random(23)
    for _ in range(50):
        value = {"i": rng.randint(-10**6, 10**6),
                 "s": "".join(rng.choice("abcXYZ 09")
                              for _ in range(rng.randint(0, 12))),
                 "l": [rng.randint(0, 99) for _ in range(3)],
                 "b": rng.choice([True, False])}
        got = run_tool("cbor-codec", TextToolRunRequest(
            text=json.dumps(value)))
        expect = cbor_pack(value)
        assert expect is not None
        assert base64.b64decode(got["result"]["base64"]) == expect
        dec = run_tool("cbor-codec", TextToolRunRequest(
            text=got["result"]["base64"], options={"mode": "decode"}))
        assert dec["result"]["value"] == value

    from fastapi import HTTPException
    bad = [("", {}), ("not json", {}), ("{bad", {}),
           ("aGVsbG8=", {"mode": "decode"}),
           ("!!!not-base64!!!", {"mode": "decode"}),
           ('{"a": 1}', {"mode": "sideways"})]
    for text, options in bad:
        with pytest.raises(HTTPException) as exc:
            run_tool("cbor-codec",
                     TextToolRunRequest(text=text, options=options))
        assert exc.value.status_code == 400
