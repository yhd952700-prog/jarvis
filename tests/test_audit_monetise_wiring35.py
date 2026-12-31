"""Audit-monetise wiring35: short-id entry.

sqids (MIT) single exit src.common.short_id was library-layer only
(daily entry owed in its own docstring); Hughes cannot click it.
Priority useful batch from the 155 countdown (given 3 / restricted
19 / pending 133): paste numbers, get a short YouTube-like ID;
mode=decode restores the numbers. Empty/negative/non-numeric/bad
IDs fail closed 400. Reversible obscuring, not encryption.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_short_id_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "short-id" in tools
    tool = tools["short-id"]
    assert tool["library"] == "sqids"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 55
    assert tool["frontend_entry"]["example_text"]


def test_short_id_runs_blind_and_fails_closed():
    pytest.importorskip("sqids")
    from src.common.short_id import short_id_decode, short_id_encode

    ok = run_tool("short-id", TextToolRunRequest(
        text="1, 2, 3", options={}))
    assert ok["result"]["numbers"] == [1, 2, 3]
    assert ok["result"]["short_id"] == short_id_encode([1, 2, 3])
    back = run_tool("short-id", TextToolRunRequest(
        text=ok["result"]["short_id"], options={"mode": "decode"}))
    assert back["result"]["numbers"] == [1, 2, 3]
    assert back["result"]["numbers"] == short_id_decode(
        ok["result"]["short_id"])

    rng = random.Random(35)
    for _ in range(50):
        numbers = [rng.randint(0, 10**9)
                   for _ in range(rng.randint(1, 5))]
        text = ",".join(str(n) for n in numbers)
        got = run_tool("short-id",
                       TextToolRunRequest(text=text, options={}))
        assert got["result"]["short_id"] == short_id_encode(numbers)
        assert short_id_decode(got["result"]["short_id"]) == numbers

    from fastapi import HTTPException
    bad = [
        ("", {}),
        ("   ", {}),
        ("-1", {}),
        ("1.5", {}),
        ("abc", {}),
        ("1,,2", {}),
        ("1", {"mode": "bogus"}),
        ("1", {"min_length": -1}),
        ("1", {"min_length": "x"}),
        ("", {"mode": "decode"}),
        ("has space", {"mode": "decode"}),
        ("!!!", {"mode": "decode"}),
    ]
    for text, options in bad:
        with pytest.raises(HTTPException) as exc:
            run_tool("short-id",
                     TextToolRunRequest(text=text, options=options))
        assert exc.value.status_code == 400
