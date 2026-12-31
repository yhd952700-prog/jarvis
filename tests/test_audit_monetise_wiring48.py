"""Audit-monetise wiring48: lz4-codec entry.

lz4 (BSD-3-Clause) single exit src.common.lz4_compress was
library-layer only (patrol takeover40); Hughes cannot click it.
Priority useful batch from the 155 countdown (given 3 / restricted
19 / pending 133): paste text to get LZ4 base64 (options
mode=decode reverses, level 0-12). Empty/bad base64/bad payload/
bad mode/bad level fail closed 400.
"""
import base64
import random
import string

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_lz4_codec_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "lz4-codec" in tools
    tool = tools["lz4-codec"]
    assert tool["library"] == "lz4"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 63
    assert tool["frontend_entry"]["example_text"]


def test_lz4_codec_runs_blind_and_fails_closed():
    pytest.importorskip("lz4")
    from src.common.lz4_compress import lz4_compress, lz4_decompress

    text = "贾维斯 lz4 入口 " * 5
    ok = run_tool("lz4-codec", TextToolRunRequest(text=text, options={}))
    assert base64.b64decode(ok["result"]["base64"]) == \
        lz4_compress(text.encode("utf-8"), level=0)
    back = run_tool("lz4-codec", TextToolRunRequest(
        text=ok["result"]["base64"], options={"mode": "decode"}))
    assert back["result"]["text"] == text

    rng = random.Random(48)
    alphabet = string.ascii_letters + string.digits + " 中文贾维斯"
    for _ in range(50):
        sample = "".join(rng.choice(alphabet)
                         for _ in range(rng.randrange(1, 300)))
        level = rng.randrange(0, 13)
        got = run_tool("lz4-codec", TextToolRunRequest(
            text=sample, options={"level": level}))
        packed = base64.b64decode(got["result"]["base64"])
        assert packed == lz4_compress(sample.encode("utf-8"), level=level)
        assert lz4_decompress(packed, max_output_size=1_000_000) == \
            sample.encode("utf-8")
        rev = run_tool("lz4-codec", TextToolRunRequest(
            text=got["result"]["base64"], options={"mode": "decode"}))
        assert rev["result"]["text"] == sample

    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("!!!not-base64!!!", {"mode": "decode"}),
        (base64.b64encode(b"not an lz4 frame").decode(),
         {"mode": "decode"}),
        ("hello", {"mode": "bogus"}),
        ("hello", {"level": -1}),
        ("hello", {"level": 13}),
        ("hello", {"level": True}),
        ("hello", {"level": "3"}),
    ]:
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as excinfo:
            run_tool("lz4-codec", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
