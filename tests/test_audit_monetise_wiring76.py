"""Audit-monetise wiring76: trash-check (send2trash) entry.

send2trash (BSD-3-Clause) single exit src.common.os_trash had no
daily entry. Type "status" and learn whether the OS trash/recycle
bin backend is installed -- status only, never moves/deletes any
file. Malformed input fails closed 400.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_trash_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "trash-check" in tools
    tool = tools["trash-check"]
    assert tool["library"] == "send2trash"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 116
    assert tool["frontend_entry"]["example_text"]


def test_trash_check_runs_blind_and_fails_closed():
    from src.common.os_trash import os_trash_status

    ok = run_tool("trash-check", TextToolRunRequest(
        text="status", options={}))
    assert ok["result"] == os_trash_status()
    assert ok["result"]["engine"] == "send2trash"
    assert set(ok["result"]) == {"engine", "available", "version"}

    rng = random.Random(76)
    for _ in range(50):
        text = rng.choice(["status", " status ", "STATUS", "Status"])
        got = run_tool("trash-check", TextToolRunRequest(
            text=text, options={}))["result"]
        assert got == os_trash_status()

    for bad_text, bad_options in [
        ("", {}),
        ("delete", {}),
        ("/tmp/x", {}),
        ("status", {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("trash-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
