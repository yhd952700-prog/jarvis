"""Audit-monetise wiring15: ordered-unique patrol library daily entry.

ordered-set (MIT) single exit src.common.ordered_unique was
library-layer only (zero production callers) with no text-tools
catalog entry Hughes could reach.
"""
import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_ordered_unique_in_catalog_connected():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "ordered-unique" in tools
    tool = tools["ordered-unique"]
    assert tool["library"] == "ordered-set"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 40
    assert tool["frontend_entry"]["example_text"]


def test_ordered_unique_runs_and_fails_closed():
    pytest.importorskip("ordered_set")
    ok = run_tool("ordered-unique",
                  TextToolRunRequest(text="b\na\nb\nc\na", options={}))
    assert ok["result"]["items"] == ["b", "a", "c"]
    assert ok["result"]["count"] == 3
    assert ok["result"]["removed"] == 2
    nums = run_tool("ordered-unique",
                    TextToolRunRequest(text="x",
                                       options={"items": [3, 1, 3, 2, 1]}))
    assert nums["result"]["items"] == [3, 1, 2]
    from fastapi import HTTPException
    for text, options in [("", {}),
                          ("x", {"items": [1, "a"]}),
                          ("x", {"items": "abc"}),
                          ("x", {"items": [True, 1]})]:
        with pytest.raises(HTTPException) as exc:
            run_tool("ordered-unique",
                     TextToolRunRequest(text=text, options=options))
        assert exc.value.status_code == 400
