"""Audit-monetise wiring11: zh-segment patrol library gets a daily entry.

jieba (MIT) single exit src.common.zh_segment was library-layer
only with no text-tools catalog entry Hughes could reach.
"""
import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_zh_segment_in_catalog_connected():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "zh-segment" in tools
    tool = tools["zh-segment"]
    assert tool["library"] == "jieba"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 37
    assert tool["frontend_entry"]["example_text"]


def test_zh_segment_runs_and_fails_closed():
    pytest.importorskip("jieba")
    ok = run_tool("zh-segment", TextToolRunRequest(
        text="智能员工平台帮助 Hughes 干活"))
    tokens = ok["result"]["tokens"]
    assert tokens and all(isinstance(t, str) and t for t in tokens)
    assert "智能" in tokens or "员工" in tokens or "平台" in tokens
    assert ok["result"]["count"] == len(tokens)
    kw = run_tool("zh-segment", TextToolRunRequest(
        text="智能员工平台智能员工平台智能员工平台",
        options={"top_k": 3}))
    assert kw["result"]["keywords"]
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc:
        run_tool("zh-segment", TextToolRunRequest(text="   "))
    assert exc.value.status_code == 400
    with pytest.raises(HTTPException) as exc:
        run_tool("zh-segment", TextToolRunRequest(
            text="智能员工平台", options={"top_k": 0}))
    assert exc.value.status_code == 400
