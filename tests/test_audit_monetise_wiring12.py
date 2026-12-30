"""Audit-monetise wiring12: display-width patrol library gets a daily entry.

wcwidth (MIT) single exit src.common.display_width was library-layer
only with no text-tools catalog entry Hughes could reach.
"""
import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_display_width_in_catalog_connected():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "display-width" in tools
    tool = tools["display-width"]
    assert tool["library"] == "wcwidth"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 38
    assert tool["frontend_entry"]["example_text"]


def test_display_width_runs_and_fails_closed():
    pytest.importorskip("wcwidth")
    ok = run_tool("display-width", TextToolRunRequest(text="中文a"))
    assert ok["result"]["width"] == 5
    assert ok["result"]["chars"] == 3
    assert ok["result"]["per_char"] == [2, 2, 1]
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc:
        run_tool("display-width", TextToolRunRequest(text="a\tb"))
    assert exc.value.status_code == 400
