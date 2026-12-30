"""Audit-monetise wiring14: barcode-generate patrol library daily entry.

python-barcode (MIT) single exit src.common.barcode_generate was
library-layer only (zero production callers) with no text-tools
catalog entry Hughes could reach.
"""
import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_barcode_generate_in_catalog_connected():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "barcode-generate" in tools
    tool = tools["barcode-generate"]
    assert tool["library"] == "python-barcode"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 39
    assert tool["frontend_entry"]["example_text"]


def test_barcode_generate_runs_and_fails_closed():
    pytest.importorskip("barcode")
    ok = run_tool("barcode-generate",
                  TextToolRunRequest(text="Jarvis-123",
                                     options={"format": "code128"}))
    assert ok["result"]["format"] == "code128"
    assert ok["result"]["fullcode"] == "Jarvis-123"
    assert "<svg" in ok["result"]["svg"]
    ean = run_tool("barcode-generate",
                   TextToolRunRequest(text="590123412345",
                                      options={"format": "ean13"}))
    assert ean["result"]["fullcode"].startswith("590123412345")
    from fastapi import HTTPException
    for text, options in [("123", {"format": "ean13"}),
                          ("x", {"format": "nope"}),
                          ("", {"format": "code128"})]:
        with pytest.raises(HTTPException) as exc:
            run_tool("barcode-generate",
                     TextToolRunRequest(text=text, options=options))
        assert exc.value.status_code == 400
