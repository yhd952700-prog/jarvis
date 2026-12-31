"""Audit-monetise wiring50: snappy-codec entry.

python-snappy (BSD-3-Clause) single exit src.common.snappy_compress
was library-layer only (patrol takeover42); Hughes cannot click it.
Priority useful batch from the 155 countdown (given 3 / restricted
19 / pending 133): paste text to get Snappy base64, mode=decode
reverses. Empty/bad base64/bad payload/bad mode fail closed 400.
"""
import base64
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_snappy_codec_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "snappy-codec" in tools
    tool = tools["snappy-codec"]
    assert tool["library"] == "python-snappy"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 65
    assert tool["frontend_entry"]["example_text"]


def test_snappy_codec_runs_blind_and_fails_closed():
    pytest.importorskip("snappy")
    from src.common.snappy_compress import snappy_compress, snappy_decompress

    text = "贾维斯 snappy 入口 " * 5
    ok = run_tool("snappy-codec", TextToolRunRequest(text=text, options={}))
    packed = base64.b64decode(ok["result"]["base64"])
    assert packed == snappy_compress(text.encode("utf-8"))
    back = run_tool("snappy-codec", TextToolRunRequest(
        text=ok["result"]["base64"], options={"mode": "decode"}))
    assert back["result"]["text"] == text

    rng = random.Random(50)
    pieces = ["中文", "abc", "123", "贾维斯", "Jarvis", " ", "。", "AI", "2026"]
    for _ in range(50):
        sample = "".join(rng.choice(pieces)
                         for _ in range(rng.randrange(1, 40)))
        if not sample.strip():
            continue
        got = run_tool("snappy-codec",
                       TextToolRunRequest(text=sample, options={}))
        raw = base64.b64decode(got["result"]["base64"])
        assert raw == snappy_compress(sample.encode("utf-8"))
        assert snappy_decompress(raw, max_output_size=1_000_000) == \
            sample.encode("utf-8")
        rev = run_tool("snappy-codec", TextToolRunRequest(
            text=got["result"]["base64"], options={"mode": "decode"}))
        assert rev["result"]["text"] == sample

    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("not!base64!", {"mode": "decode"}),
        (base64.b64encode(b"garbage!!").decode(), {"mode": "decode"}),
        ("中文abc", {"mode": "bogus"}),
    ]:
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as excinfo:
            run_tool("snappy-codec", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
