"""Audit-monetise wiring29: brotli-codec entry.

brotli (MIT) single exit src.common.brotli_compress was library-layer
only; Hughes cannot click it. Priority useful batch from the 155
countdown (given 3 / restricted 19 / pending 133): paste text to get
Brotli base64, options.mode=decode reverses. Invalid input fails
closed with 400.
"""
import base64
import random
import string

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_brotli_codec_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "brotli-codec" in tools
    tool = tools["brotli-codec"]
    assert tool["library"] == "brotli"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 50
    assert tool["frontend_entry"]["example_text"]


def test_brotli_codec_runs_blind_and_fails_closed():
    pytest.importorskip("brotli")
    from src.common.brotli_compress import brotli_compress, brotli_decompress

    text = "贾维斯 brotli 入口 " * 20
    ok = run_tool("brotli-codec", TextToolRunRequest(text=text, options={}))
    raw = base64.b64decode(ok["result"]["base64"])
    assert raw == brotli_compress(text.encode("utf-8"))
    assert ok["result"]["bytes_in"] == len(text.encode("utf-8"))
    assert ok["result"]["bytes_out"] == len(raw)

    back = run_tool("brotli-codec", TextToolRunRequest(
        text=ok["result"]["base64"], options={"mode": "decode"}))
    assert back["result"]["text"] == text

    rng = random.Random(29)
    for _ in range(50):
        sample = "".join(rng.choice(string.ascii_letters + " 0123")
                         for _ in range(rng.randint(1, 200)))
        got = run_tool("brotli-codec",
                       TextToolRunRequest(text=sample, options={}))
        packed = base64.b64decode(got["result"]["base64"])
        assert packed == brotli_compress(sample.encode("utf-8"))
        assert brotli_decompress(
            packed, max_output_size=1_000_000) == sample.encode("utf-8")

    from fastapi import HTTPException
    bad_calls = [
        ("", {}),
        ("   ", {}),
        ("not base64 !!!", {"mode": "decode"}),
        (base64.b64encode(b"not brotli").decode(), {"mode": "decode"}),
        ("hello", {"mode": "bogus"}),
        ("hello", {"quality": 99}),
        ("hello", {"quality": "high"}),
    ]
    for bad_text, options in bad_calls:
        with pytest.raises(HTTPException) as exc:
            run_tool("brotli-codec",
                     TextToolRunRequest(text=bad_text, options=options))
        assert exc.value.status_code == 400
