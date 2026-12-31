"""Audit-monetise wiring55: rtf-to-text entry.

striprtf (BSD-3-Clause) single exit src.common.rtf_text was
library-layer only; Hughes cannot click it. Priority useful batch
from the 155 countdown (given 3 / restricted 19 / pending 133):
paste an RTF document (Word/TextEdit rich text), get plain text.
Non-RTF garbage and bad options fail closed 400.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_rtf_to_text_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "rtf-to-text" in tools
    tool = tools["rtf-to-text"]
    assert tool["library"] == "striprtf"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 70
    assert tool["frontend_entry"]["example_text"]


def test_rtf_to_text_runs_blind_and_fails_closed():
    pytest.importorskip("striprtf")
    from src.common.rtf_text import rtf_to_plain_text

    sample = r"{\rtf1\ansi Hello \b World\b0\par Second line}"
    ok = run_tool("rtf-to-text", TextToolRunRequest(
        text=sample, options={}))
    assert ok["result"]["text"] == rtf_to_plain_text(sample)
    assert ok["result"]["text"] == "Hello World\nSecond line"
    assert ok["result"]["chars"] == len(ok["result"]["text"])
    assert ok["result"]["lines"] == 2

    rng = random.Random(55)
    words = ["alpha", "beta", "gamma", "delta", "omega", "kappa"]
    for _ in range(50):
        lines = [" ".join(rng.choice(words)
                           for _ in range(rng.randint(1, 5)))
                 for _ in range(rng.randint(1, 4))]
        doc = r"{\rtf1\ansi " + r"\par ".join(lines) + "}"
        got = run_tool("rtf-to-text", TextToolRunRequest(
            text=doc, options={}))
        assert got["result"]["text"] == rtf_to_plain_text(doc)
        assert got["result"]["chars"] == len(got["result"]["text"])

    from fastapi import HTTPException
    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("plain text, not rtf", {}),
        ('{"json": true}', {}),
        (sample, {"mode": "bogus"}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("rtf-to-text", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
