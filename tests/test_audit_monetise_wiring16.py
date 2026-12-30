"""Audit-monetise wiring16: jsonl-codec patrol library daily entry.

jsonlines (BSD-3-Clause) single exit src.common.jsonl_codec was
library-layer only (zero production callers) with no text-tools
catalog entry Hughes could reach.
"""
import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_jsonl_codec_in_catalog_connected():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "jsonl-codec" in tools
    tool = tools["jsonl-codec"]
    assert tool["library"] == "jsonlines"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 41
    assert tool["frontend_entry"]["example_text"]


def test_jsonl_codec_runs_and_fails_closed():
    pytest.importorskip("jsonlines")
    ok = run_tool("jsonl-codec",
                  TextToolRunRequest(text='{"a": 1}\n{"b": 2}', options={}))
    assert ok["result"]["rows"] == [{"a": 1}, {"b": 2}]
    assert ok["result"]["count"] == 2
    dumped = run_tool("jsonl-codec",
                      TextToolRunRequest(
                          text="x",
                          options={"mode": "dump",
                                   "rows": [{"a": 1}, [1, 2]]}))
    assert dumped["result"]["jsonl"] == '{"a": 1}\n[1, 2]\n'
    from fastapi import HTTPException
    for text, options in [("", {}),
                          ("not json", {}),
                          ('{"a": 1}\n\n{"b": 2}', {}),
                          ("x", {"mode": "dump"}),
                          ("x", {"mode": "dump", "rows": [None]}),
                          ("x", {"mode": "bogus"})]:
        with pytest.raises(HTTPException) as exc:
            run_tool("jsonl-codec",
                     TextToolRunRequest(text=text, options=options))
        assert exc.value.status_code == 400
