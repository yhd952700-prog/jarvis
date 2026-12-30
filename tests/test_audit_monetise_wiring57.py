"""Audit-monetise wiring57: html-sanitize entry.

nh3 (MIT) single exit src.common.html_sanitize was library-layer
only; Hughes cannot click it. Priority useful batch from the 155
countdown (given 3 / restricted 19 / pending 133): paste HTML,
get script/event/javascript: stripped safe HTML (or plain text /
escaped text via options.mode). Bad mode/empty fail closed 400.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_html_sanitize_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "html-sanitize" in tools
    tool = tools["html-sanitize"]
    assert tool["library"] == "nh3"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 72
    assert tool["frontend_entry"]["example_text"]


def test_html_sanitize_runs_blind_and_fails_closed():
    pytest.importorskip("nh3")
    from src.common.html_sanitize import (
        clean_html_fragment, escape_html_text, strip_html_to_text)

    sample = ('<p onclick="evil()">你好 <b>Jarvis</b></p>'
              '<script>alert(1)</script>'
              '<a href="javascript:alert(1)">点我</a>')
    ok = run_tool("html-sanitize", TextToolRunRequest(
        text=sample, options={}))
    assert ok["result"]["result"] == clean_html_fragment(sample)
    assert "script" not in ok["result"]["result"]
    assert "onclick" not in ok["result"]["result"]
    assert "javascript:" not in ok["result"]["result"]
    assert ok["result"]["changed"] is True

    for mode, fn in [("text", strip_html_to_text),
                     ("escape", escape_html_text)]:
        got = run_tool("html-sanitize", TextToolRunRequest(
            text=sample, options={"mode": mode}))
        assert got["result"]["result"] == fn(sample)
        assert got["result"]["mode"] == mode

    rng = random.Random(57)
    for _ in range(50):
        word = rng.choice(["alpha", "贾维斯", "订单", "hello"])
        html = ("<div><p>%s %d</p><script>x()</script>"
                "<a href=\"https://example.com\" onmouseover=\"e()\">l</a>"
                "</div>" % (word, rng.randint(0, 999)))
        got = run_tool("html-sanitize", TextToolRunRequest(
            text=html, options={}))
        assert got["result"]["result"] == clean_html_fragment(html)
        assert "script" not in got["result"]["result"]
        assert "onmouseover" not in got["result"]["result"]

    from fastapi import HTTPException
    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        (sample, {"mode": "bogus"}),
        (sample, {"mode": 1}),
        (sample, {"extra": True}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("html-sanitize", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
