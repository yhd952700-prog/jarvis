"""Audit-monetise wiring17: frozen-mapping patrol library daily entry.

immutabledict (MIT) single exit src.common.frozen_mapping was
library-layer only (zero production callers) with no text-tools
catalog entry Hughes could reach.
"""
import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_frozen_mapping_in_catalog_connected():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "frozen-mapping" in tools
    tool = tools["frozen-mapping"]
    assert tool["library"] == "immutabledict"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 42
    assert tool["frontend_entry"]["example_text"]


def test_frozen_mapping_runs_and_fails_closed():
    pytest.importorskip("immutabledict")
    ok = run_tool("frozen-mapping",
                  TextToolRunRequest(
                      text='{"name": "jarvis", "count": 3, "on": true}',
                      options={}))
    assert ok["result"]["mapping"] == {"name": "jarvis", "count": 3,
                                       "on": True}
    assert ok["result"]["count"] == 3
    assert ok["result"]["hashable"] is True
    from fastapi import HTTPException
    for text in ["", "not json", "[1, 2]", '{"a": {"b": 1}}',
                 '{"a": [1, 2]}', '{"a": 1, "a": 2}', "{}"]:
        with pytest.raises(HTTPException) as exc:
            run_tool("frozen-mapping",
                     TextToolRunRequest(text=text, options={}))
        assert exc.value.status_code == 400
