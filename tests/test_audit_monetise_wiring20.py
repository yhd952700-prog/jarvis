"""Audit-monetise wiring20: dead-code-scan entry + audit countdown.

vulture (MIT) single exit src.common.dead_code_scan was library-layer
only with no text-tools entry. Hughes asked why 100+ audited projects
were not given directly to Jarvis: countdown doc must sum to total.
"""
import pathlib

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_dead_code_scan_in_catalog_and_countdown_sums():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "dead-code-scan" in tools
    tool = tools["dead-code-scan"]
    assert tool["library"] == "vulture"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 43
    assert tool["frontend_entry"]["example_text"]
    doc = pathlib.Path("docs/AUDIT-COUNTDOWN-20261230.md").read_text(
        encoding="utf-8")
    assert "155" in doc and "已直接给 3" in doc
    assert "受限学设计 19" in doc and "待给/待核 133" in doc


def test_dead_code_scan_runs_and_fails_closed():
    pytest.importorskip("vulture")
    ok = run_tool("dead-code-scan", TextToolRunRequest(
        text="def used():\n    return 1\n\ndef unused_xyz():\n    return 2\n\nprint(used())\n",
        options={}))
    names = {f["name"] for f in ok["result"]["findings"]}
    assert "unused_xyz" in names
    from fastapi import HTTPException
    for text in ["", "def broken(:", "\x00"]:
        with pytest.raises(HTTPException) as exc:
            run_tool("dead-code-scan",
                     TextToolRunRequest(text=text, options={}))
        assert exc.value.status_code == 400
