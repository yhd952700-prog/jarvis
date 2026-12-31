"""Hot-2026: MarkItDown (microsoft/markitdown MIT) true install.

Judgement layer existed (ingest_value) + MCP preset disabled; real
conversion did not. Single exit src.common.markdown_convert over
markitdown[pdf,docx,pptx], bytes+explicit format only, plugins off,
no URL/cloud route. Entry doc-to-markdown: base64 + options.format.
Bad magic / unknown format / extra options fail closed 400; missing
library honest 503 upstream. Firecrawl AGPL not taken (restricted).
"""
import base64
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool

HTML = b"<h1>Quote</h1><p>500 pcs</p>"


def test_doc_to_markdown_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "doc-to-markdown" in tools
    tool = tools["doc-to-markdown"]
    assert tool["library"] == "markitdown"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 89
    assert tool["frontend_entry"]["example_text"]


def test_doc_to_markdown_runs_blind_and_fails_closed():
    pytest.importorskip("markitdown")
    from src.common.markdown_convert import convert_to_markdown

    ok = run_tool("doc-to-markdown", TextToolRunRequest(
        text=base64.b64encode(HTML).decode(),
        options={"format": "html"}))
    assert "# Quote" in ok["result"]["markdown"]
    assert ok["result"]["format"] == "html"

    rng = random.Random(2026)
    for i in range(50):
        title = rng.choice(["Quote", "Order", "Invoice", "Spec"])
        qty = rng.randrange(1, 10000)
        raw = f"<h1>{title} {i}</h1><p>{qty} pcs</p>".encode()
        want = convert_to_markdown(raw, "html")
        got = run_tool("doc-to-markdown", TextToolRunRequest(
            text=base64.b64encode(raw).decode(),
            options={"format": "html"}))["result"]["markdown"]
        assert got == want
        assert f"# {title} {i}" in got

    for bad_text, bad_options in [
        ("", {"format": "html"}),
        ("not!base64!", {"format": "html"}),
        (base64.b64encode(HTML).decode(), {}),
        (base64.b64encode(HTML).decode(), {"format": "exe"}),
        (base64.b64encode(b"garbage").decode(), {"format": "pdf"}),
        (base64.b64encode(b"garbage").decode(), {"format": "docx"}),
        (base64.b64encode(HTML).decode(),
         {"format": "html", "extra": 1}),
        ("https://example.com/a.pdf", {"format": "pdf"}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("doc-to-markdown", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
