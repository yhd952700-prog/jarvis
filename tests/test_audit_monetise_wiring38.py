"""Audit-monetise wiring38: msgpack-codec entry.

msgpack (Apache-2.0) single exit src.common.msgpack_codec was
library-layer only (patrol takeover15); Hughes cannot click it.
Priority useful batch from the 155 countdown (given 3 / restricted
19 / pending 133): paste JSON to get MessagePack base64, or paste
base64 with options mode=decode to get the value back (null
included). Empty/bad JSON/bad base64/corrupt payload/non-finite
numbers fail closed 400.
"""
import base64
import json
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_msgpack_codec_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "msgpack-codec" in tools
    tool = tools["msgpack-codec"]
    assert tool["library"] == "msgpack"
    assert tool["licence"] == "Apache-2.0"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 57
    assert tool["frontend_entry"]["example_text"]


def test_msgpack_codec_runs_blind_and_fails_closed():
    pytest.importorskip("msgpack")
    from src.common.msgpack_codec import msgpack_pack

    ok = run_tool("msgpack-codec", TextToolRunRequest(
        text='{"name": "jarvis", "n": 3}', options={}))
    packed = msgpack_pack({"name": "jarvis", "n": 3})
    assert ok["result"]["base64"] == base64.b64encode(packed).decode("ascii")
    assert ok["result"]["bytes"] == len(packed)

    back = run_tool("msgpack-codec", TextToolRunRequest(
        text=ok["result"]["base64"], options={"mode": "decode"}))
    assert back["result"]["value"] == {"name": "jarvis", "n": 3}

    null_back = run_tool("msgpack-codec", TextToolRunRequest(
        text=base64.b64encode(msgpack_pack(None)).decode("ascii"),
        options={"mode": "decode"}))
    assert null_back["result"]["value"] is None

    rng = random.Random(38)
    for _ in range(50):
        value = {"k%d" % rng.randint(0, 9): rng.choice(
            [rng.randint(-999, 999), rng.random(), "文字%d" % rng.randint(0, 99),
             True, None, [rng.randint(0, 9) for _ in range(3)]])}
        got = run_tool("msgpack-codec", TextToolRunRequest(
            text=json.dumps(value), options={}))
        expect = msgpack_pack(value)
        assert got["result"]["base64"] == \
            base64.b64encode(expect).decode("ascii")
        roundtrip = run_tool("msgpack-codec", TextToolRunRequest(
            text=got["result"]["base64"], options={"mode": "decode"}))
        assert roundtrip["result"]["value"] == value

    from fastapi import HTTPException
    bad = [("", {}), ("   ", {}), ("{bad json", {}), ("NaN", {}),
           ('{"a": Infinity}', {}),
           ("hello", {"mode": "sideways"}),
           ("!!!not-base64!!!", {"mode": "decode"}),
           (base64.b64encode(b"\xc1").decode("ascii"), {"mode": "decode"})]
    for text, options in bad:
        with pytest.raises(HTTPException) as exc:
            run_tool("msgpack-codec",
                     TextToolRunRequest(text=text, options=options))
        assert exc.value.status_code == 400
