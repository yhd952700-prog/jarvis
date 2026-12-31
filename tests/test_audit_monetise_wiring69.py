"""Audit-monetise wiring69: xml-check (lxml) entry.

lxml (BSD-3-Clause, Copyright (c) 2004 Infrae, LICENSE read) single
exit src.common.xml_parse was library-layer only: hardened XML
parsing (no DOCTYPE/entities/network) with no daily entry Hughes
could click. Priority useful batch from the 155 countdown (given 3 /
restricted 19 / pending 133): paste supplier / buyer XML, get root
tag, child tags, element count and a capped text preview through
the hardened single exit. Empty, malformed, DOCTYPE-bearing or
extra-options input fails closed 400; a missing library is an
honest 503 upstream.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_xml_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "xml-check" in tools
    tool = tools["xml-check"]
    assert tool["library"] == "lxml"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 84
    assert tool["frontend_entry"]["example_text"]


def test_xml_check_runs_blind_and_fails_closed():
    pytest.importorskip("lxml")
    from src.common.xml_parse import XmlParseError, parse_xml

    ok = run_tool("xml-check", TextToolRunRequest(
        text='<order id="A1"><item>Widget</item><qty>500</qty></order>',
        options={}))
    assert ok["result"]["root_tag"] == "order"
    assert ok["result"]["child_tags"] == ["item", "qty"]
    assert ok["result"]["child_count"] == 2
    assert ok["result"]["element_count"] == 3
    assert "Widget" in ok["result"]["text_preview"]

    rng = random.Random(69)
    for _ in range(50):
        n = rng.randint(0, 8)
        children = "".join(
            f"<c{i}>{rng.randint(0, 999)}</c{i}>" for i in range(n))
        doc = rng.choice([
            f"<root>{children}</root>",
            f'<root xmlns="urn:x">{children}</root>',
            "<root><unclosed></root>",
            '<!DOCTYPE root [<!ENTITY x "y">]><root>&x;</root>',
            "not xml at all",
            "",
        ])
        try:
            root = parse_xml(doc)
        except XmlParseError:
            with pytest.raises(HTTPException) as excinfo:
                run_tool("xml-check", TextToolRunRequest(
                    text=doc, options={}))
            assert excinfo.value.status_code == 400
            continue
        got = run_tool("xml-check", TextToolRunRequest(
            text=doc, options={}))["result"]
        assert got["child_count"] == len(root)
        assert got["element_count"] == sum(1 for _ in root.iter())
        assert got["root_tag"] == root.tag.rsplit("}", 1)[-1]

    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("<root/>", {"extra": 1}),
        ("<root><a></root>", {}),
        ('<!DOCTYPE r [<!ENTITY x "y">]><r>&x;</r>', {}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("xml-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
