"""Audit-monetise wiring27: grammar-parse entry.

lark (MIT) single exit src.common.grammar_parse was library-layer
only (patrol takeover86); Hughes cannot click it. Priority useful
batch from the 155 countdown (given 3 / restricted 19 / pending
133): paste text plus options.grammar (EBNF) to get the plain parse
tree. Invalid input fails closed with 400.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool

GRAMMAR = (
    "start: expr\n"
    "?expr: term ((\"+\"|\"-\") term)*\n"
    "?term: NUMBER\n"
    "%import common.NUMBER\n"
    "%import common.WS\n"
    "%ignore WS\n"
)


def test_grammar_parse_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "grammar-parse" in tools
    tool = tools["grammar-parse"]
    assert tool["library"] == "lark"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 49
    assert tool["frontend_entry"]["example_text"]


def test_grammar_parse_runs_blind_and_fails_closed():
    pytest.importorskip("lark")
    from src.common.grammar_parse import parse_with_grammar

    ok = run_tool("grammar-parse", TextToolRunRequest(
        text="1 + 2 - 3", options={"grammar": GRAMMAR}))
    assert ok["result"]["tree"] == parse_with_grammar(GRAMMAR, "1 + 2 - 3")
    assert ok["result"]["tree"]["rule"] == "start"

    rng = random.Random(27)
    for _ in range(50):
        nums = [rng.randint(0, 99) for _ in range(rng.randint(1, 5))]
        text = " + ".join(str(n) for n in nums)
        got = run_tool("grammar-parse", TextToolRunRequest(
            text=text, options={"grammar": GRAMMAR}))
        assert got["result"]["tree"] == parse_with_grammar(GRAMMAR, text)

    from fastapi import HTTPException
    bad_calls = [
        ("", {"grammar": GRAMMAR}),
        ("1 + 2", {}),
        ("1 + 2", {"grammar": ""}),
        ("1 + 2", {"grammar": "not a grammar !!!"}),
        ("1 +", {"grammar": GRAMMAR}),
        ("abc", {"grammar": GRAMMAR}),
        ("1", {"grammar": "%import os.path\nstart: NUMBER\n"
                           "%import common.NUMBER\n"}),
    ]
    for text, options in bad_calls:
        with pytest.raises(HTTPException) as exc:
            run_tool("grammar-parse",
                     TextToolRunRequest(text=text, options=options))
        assert exc.value.status_code == 400
