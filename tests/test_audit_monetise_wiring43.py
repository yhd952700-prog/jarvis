"""Audit-monetise wiring43: zstd-codec entry.

zstandard (BSD-3-Clause) single exit src.common.zstd_compress was
library-layer only (patrol takeover14); Hughes cannot click it.
Priority useful batch from the 155 countdown (given 3 / restricted
19 / pending 133): paste text to get zstd base64 (options
mode=decode reverses, options level 1-22). Empty/bad base64/bad
payload/bad level fail closed 400.
"""
import base64
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_zstd_codec_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "zstd-codec" in tools
    tool = tools["zstd-codec"]
    assert tool["library"] == "zstandard"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 60
    assert tool["frontend_entry"]["example_text"]


def test_zstd_codec_runs_blind_and_fails_closed():
    pytest.importorskip("zstandard")
    from src.common.zstd_compress import zstd_compress, zstd_decompress

    text = "贾维斯 zstd 入口 " * 5
    ok = run_tool("zstd-codec", TextToolRunRequest(text=text, options={}))
    packed = base64.b64decode(ok["result"]["base64"])
    assert packed == zstd_compress(text.encode("utf-8"), level=3)
    assert ok["result"]["bytes_in"] == len(text.encode("utf-8"))
    assert ok["result"]["bytes_out"] == len(packed)

    back = run_tool("zstd-codec", TextToolRunRequest(
        text=ok["result"]["base64"], options={"mode": "decode"}))
    assert back["result"]["text"] == text

    rng = random.Random(43)
    words = "jarvis zstd 压缩 文字 入口 test data 12345 "
    for _ in range(50):
        sample = "".join(rng.choice(words)
                         for _ in range(rng.randint(1, 60)))
        if not sample.strip():
            continue
        got = run_tool("zstd-codec", TextToolRunRequest(
            text=sample, options={"level": rng.randint(1, 19)}))
        raw = base64.b64decode(got["result"]["base64"])
        assert zstd_decompress(raw, max_output_size=1_000_000) == \
            sample.encode("utf-8")

    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("not-base64!!", {"mode": "decode"}),
        (base64.b64encode(b"not zstd").decode(), {"mode": "decode"}),
        ("hello", {"mode": "bogus"}),
        ("hello", {"level": 0}),
        ("hello", {"level": 99}),
        ("hello", {"level": True}),
        ("hello", {"level": "3"}),
    ]:
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as excinfo:
            run_tool("zstd-codec", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
