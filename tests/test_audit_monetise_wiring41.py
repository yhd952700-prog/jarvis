"""Audit-monetise wiring41: chinese-numerals entry.

cn2an (MIT) single exit src.common.chinese_numerals was library-layer
only (patrol takeover92); Hughes cannot click it. Priority useful
batch from the 155 countdown (given 3 / restricted 19 / pending 133):
paste an Arabic number to get Chinese numerals (options mode=low/up/
rmb for plain/formal/RMB amount-in-words), or paste Chinese numerals
with options mode=parse to get the number back. Empty/garbage/bad
mode/out-of-range fail closed 400.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_chinese_numerals_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "chinese-numerals" in tools
    tool = tools["chinese-numerals"]
    assert tool["library"] == "cn2an"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 58
    assert tool["frontend_entry"]["example_text"]


def test_chinese_numerals_runs_blind_and_fails_closed():
    pytest.importorskip("cn2an")
    from src.common.chinese_numerals import arabic_to_chinese

    ok = run_tool("chinese-numerals", TextToolRunRequest(
        text="1234567", options={}))
    assert ok["result"]["chinese"] == arabic_to_chinese("1234567", "low")
    assert ok["result"]["mode"] == "low"

    rmb = run_tool("chinese-numerals", TextToolRunRequest(
        text="1234.56", options={"mode": "rmb"}))
    assert rmb["result"]["chinese"] == arabic_to_chinese("1234.56", "rmb")

    back = run_tool("chinese-numerals", TextToolRunRequest(
        text=ok["result"]["chinese"], options={"mode": "parse"}))
    assert back["result"]["value"] == 1234567

    rng = random.Random(41)
    for _ in range(50):
        n = rng.randint(0, 999999999)
        got = run_tool("chinese-numerals", TextToolRunRequest(
            text=str(n), options={}))
        assert got["result"]["chinese"] == arabic_to_chinese(str(n), "low")
        roundtrip = run_tool("chinese-numerals", TextToolRunRequest(
            text=got["result"]["chinese"], options={"mode": "parse"}))
        assert roundtrip["result"]["value"] == n

    from fastapi import HTTPException
    bad = [("", {}), ("   ", {}), ("hello", {}), ("1,000", {}),
           ("1e5", {}), ("1234.567", {"mode": "rmb"}),
           ("99999999999999999", {}),
           ("123", {"mode": "sideways"}),
           ("not chinese", {"mode": "parse"}),
           ("", {"mode": "parse"})]
    for text, options in bad:
        with pytest.raises(HTTPException) as exc:
            run_tool("chinese-numerals",
                     TextToolRunRequest(text=text, options=options))
        assert exc.value.status_code == 400
