"""Audit-monetise wiring34: brace-expand entry.

bracex (MIT) single exit src.common.brace_expand was library-layer
only (terminal detection); Hughes cannot click it. Priority useful
batch from the 155 countdown (given 3 / restricted 19 / pending 133):
paste one shell brace pattern, get every expanded word. No expansion,
unsafe characters, or over-limit patterns fail closed 400.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_brace_expand_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "brace-expand" in tools
    tool = tools["brace-expand"]
    assert tool["library"] == "bracex"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 54
    assert tool["frontend_entry"]["example_text"]


def test_brace_expand_runs_blind_and_fails_closed():
    pytest.importorskip("bracex")
    from src.common.brace_expand import expand_brace_word

    ok = run_tool("brace-expand", TextToolRunRequest(
        text="photos/{cat,dog}-{1..3}.jpg", options={}))
    assert ok["result"]["count"] == 6
    assert ok["result"]["expanded"] == expand_brace_word(
        "photos/{cat,dog}-{1..3}.jpg")
    assert ok["result"]["expanded"][0] == "photos/cat-1.jpg"

    rng = random.Random(34)
    for _ in range(50):
        word = "f%d/{a,b,c}-%d.{txt,md}" % (rng.randint(0, 99),
                                            rng.randint(0, 9))
        got = run_tool("brace-expand",
                       TextToolRunRequest(text=word, options={}))
        assert got["result"]["expanded"] == expand_brace_word(word)
        assert got["result"]["count"] == 6

    from fastapi import HTTPException
    bad_texts = [
        "",
        "   ",
        "plain.txt",
        "{unbalanced",
        "a b{c,d}",
        "${HOME}/{a,b}",
        "'{a,b}'",
        "{1..1000}",
        "x" * 600 + "{a,b}",
    ]
    for bad_text in bad_texts:
        with pytest.raises(HTTPException) as exc:
            run_tool("brace-expand",
                     TextToolRunRequest(text=bad_text, options={}))
        assert exc.value.status_code == 400
