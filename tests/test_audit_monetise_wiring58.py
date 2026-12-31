"""Audit-monetise wiring58: price-extract entry.

price-parser (BSD-3-Clause) single exit src.common.price_extract was
library-layer only (patrol takeover103); Hughes cannot click it.
Priority useful batch from the 155 countdown (given 3 / restricted
19 / pending 133): paste supplier quote text, get amount+currency.
Garbage/negative/bare-number/options fail closed 400.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_price_extract_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "price-extract" in tools
    tool = tools["price-extract"]
    assert tool["library"] == "price-parser"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 73
    assert tool["frontend_entry"]["example_text"]


def test_price_extract_runs_blind_and_fails_closed():
    pytest.importorskip("price_parser")
    from src.common.price_extract import extract_price

    sample = "Supplier quote: US$7.19 / pc EXW, MOQ 500"
    ok = run_tool("price-extract", TextToolRunRequest(
        text=sample, options={}))
    assert ok["result"] == extract_price(sample)
    assert ok["result"]["amount"] == "7.19"
    assert ok["result"]["currency"]

    rng = random.Random(58)
    for _ in range(50):
        amount = rng.randint(1, 9999)
        cents = rng.randint(0, 99)
        cur = rng.choice(["USD", "EUR", "GBP", "HKD"])
        text = "quote %s %d.%02d per unit" % (cur, amount, cents)
        got = run_tool("price-extract", TextToolRunRequest(
            text=text, options={}))
        assert got["result"] == extract_price(text)
        assert got["result"]["amount"] == "%d.%02d" % (amount, cents)

    from fastapi import HTTPException
    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("no price here", {}),
        ("free", {}),
        ("-5 USD", {}),
        ("42", {}),
        (sample, {"extra": True}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("price-extract", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
