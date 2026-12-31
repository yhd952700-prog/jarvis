"""Audit-monetise wiring54: idna-host entry.

idna (BSD-3-Clause) single exit src.common.idna_host was library-layer
only; Hughes cannot click it. Priority useful batch from the 155
countdown (given 3 / restricted 19 / pending 133): paste a hostname,
get its ASCII A-label (punycode) form plus fake-A-label and
invisible-character spelling flags. Garbage and bad options fail
closed 400.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_idna_host_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "idna-host" in tools
    tool = tools["idna-host"]
    assert tool["library"] == "idna"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 69
    assert tool["frontend_entry"]["example_text"]


def test_idna_host_runs_blind_and_fails_closed():
    pytest.importorskip("idna")
    from src.common.idna_host import (
        has_fake_a_label,
        hostname_has_invisible,
        to_ascii_hostname,
    )

    ok = run_tool("idna-host", TextToolRunRequest(
        text="例子.测试", options={}))
    assert ok["result"]["ascii"] == to_ascii_hostname("例子.测试")
    assert ok["result"]["ascii"].startswith("xn--")
    assert ok["result"]["is_ascii"] is False
    assert ok["result"]["fake_a_label"] is False
    assert ok["result"]["has_invisible"] is False

    plain = run_tool("idna-host", TextToolRunRequest(
        text="Mail.Example.COM.", options={}))
    assert plain["result"]["ascii"] == "mail.example.com"
    assert plain["result"]["is_ascii"] is True

    fake = run_tool("idna-host", TextToolRunRequest(
        text="xn--abc.example", options={}))
    assert fake["result"]["fake_a_label"] is True
    assert fake["result"]["ascii"] is None

    rng = random.Random(54)
    words = ["example", "例子", "münchen", "faß", "日本", "한국",
             "bücher", "café", "δοκιμή", "тест"]
    tlds = ["com", "de", "测试", "jp", "example"]
    for _ in range(50):
        host = rng.choice(words) + "." + rng.choice(tlds)
        got = run_tool("idna-host", TextToolRunRequest(
            text=host, options={}))
        assert got["result"]["ascii"] == to_ascii_hostname(host)
        assert got["result"]["fake_a_label"] == has_fake_a_label(host)
        assert got["result"]["has_invisible"] == hostname_has_invisible(host)

    from fastapi import HTTPException
    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("a b.com", {}),
        ("-bad-.com", {}),
        ("example.com..", {}),
        ("例子.测试", {"mode": "bogus"}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("idna-host", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
