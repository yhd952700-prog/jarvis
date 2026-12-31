"""Audit-monetise wiring10: yaml-edit patrol library gets a daily entry.

ruamel.yaml (MIT) single exit src.common.yaml_edit was library-layer
only (zero callers) with no text-tools catalog entry Hughes could reach.
"""
import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_yaml_edit_in_catalog_connected():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "yaml-edit" in tools
    tool = tools["yaml-edit"]
    assert tool["library"] == "ruamel.yaml"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 36
    entry = tool["frontend_entry"]
    assert entry["example_options"]["keys"] == ["name"]


def test_yaml_edit_runs_preserves_comment_and_fails_closed():
    pytest.importorskip("ruamel.yaml")
    ok = run_tool("yaml-edit", TextToolRunRequest(
        text="# keep me\nname: old\n",
        options={"keys": ["name"], "value": "new"}))
    assert "# keep me" in ok["result"]["yaml"]
    assert "name: new" in ok["result"]["yaml"]
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc:
        run_tool("yaml-edit", TextToolRunRequest(
            text="name: old\n", options={"keys": ["missing", "deep"],
                                         "value": 1}))
    assert exc.value.status_code == 400
    with pytest.raises(HTTPException) as exc:
        run_tool("yaml-edit", TextToolRunRequest(text="name: old\n"))
    assert exc.value.status_code == 400
