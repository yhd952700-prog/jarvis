"""Audit-monetise wiring49: cjk-spacing entry.

pangu 7.0.0 (MIT) single exit src.common.cjk_spacing was
library-layer only (patrol takeover97); Hughes cannot click it.
Priority useful batch from the 155 countdown (given 3 / restricted
19 / pending 133): paste Chinese/English mixed text to get proper
spacing. Empty/oversized/bad mode fail closed 400.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_cjk_spacing_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "cjk-spacing" in tools
    tool = tools["cjk-spacing"]
    assert tool["library"] == "pangu"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 64
    assert tool["frontend_entry"]["example_text"]


def test_cjk_spacing_runs_blind_and_fails_closed():
    pytest.importorskip("pangu")
    from src.common.cjk_spacing import has_proper_spacing, space_cjk_text

    text = "贾维斯Jarvis2026年真好用"
    ok = run_tool("cjk-spacing", TextToolRunRequest(text=text, options={}))
    assert ok["result"]["text"] == space_cjk_text(text)
    assert ok["result"]["proper_spacing"] is True
    assert ok["result"]["changed"] is True

    rng = random.Random(49)
    pieces = ["中文", "abc", "123", "贾维斯", "Jarvis", " ", "。", "AI", "2026"]
    for _ in range(50):
        sample = "".join(rng.choice(pieces)
                         for _ in range(rng.randrange(1, 30)))
        if not sample.strip():
            continue
        got = run_tool("cjk-spacing",
                       TextToolRunRequest(text=sample, options={}))
        assert got["result"]["text"] == space_cjk_text(sample)
        assert got["result"]["proper_spacing"] == \
            has_proper_spacing(got["result"]["text"])
        assert got["result"]["changed"] == (got["result"]["text"] != sample)

    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("中文abc", {"mode": "bogus"}),
    ]:
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as excinfo:
            run_tool("cjk-spacing", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400

    # Oversized text is refused at the request-model layer (max 100k).
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        TextToolRunRequest(text="中" * 100_001, options={})
