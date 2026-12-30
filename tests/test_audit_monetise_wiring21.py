"""Audit-monetise wiring21: file-type-sniff entry.

filetype (MIT) single exit src.common.file_sniff was library-layer
only with no text-tools entry; Hughes cannot click it. Priority
useful batch from the 155 countdown (given 3 / restricted 19 /
pending 133): paste base64, sniff real type from magic bytes.
"""
import base64

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool

PNG_HEAD = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def test_file_type_sniff_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "file-type-sniff" in tools
    tool = tools["file-type-sniff"]
    assert tool["library"] == "filetype"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 44
    assert tool["frontend_entry"]["example_text"]


def test_file_type_sniff_runs_and_fails_closed():
    pytest.importorskip("filetype")
    ok = run_tool("file-type-sniff", TextToolRunRequest(
        text=base64.b64encode(PNG_HEAD).decode(), options={}))
    assert ok["result"]["extension"] == "png"
    assert ok["result"]["mime"] == "image/png"
    from fastapi import HTTPException
    for text in ["", "!!!not-base64!!!",
                 base64.b64encode(b"plain text no magic").decode()]:
        with pytest.raises(HTTPException) as exc:
            run_tool("file-type-sniff",
                     TextToolRunRequest(text=text, options={}))
        assert exc.value.status_code == 400
