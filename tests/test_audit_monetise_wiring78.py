"""Audit-monetise wiring78: icalendar-check (icalendar) entry.

icalendar (BSD-2-Clause) is the declared .ics parse/serialise
authority (calendar_merge_job + calendar_ledger) with no daily
entry. Type "status" and learn whether the iCalendar engine is
installed and its version -- status only, never reads any calendar
or event. Malformed input fails closed 400.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_icalendar_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "icalendar-check" in tools
    tool = tools["icalendar-check"]
    assert tool["library"] == "icalendar"
    assert tool["licence"] == "BSD-2-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 123
    assert tool["frontend_entry"]["example_text"]


def test_icalendar_check_runs_blind_and_fails_closed():
    from src.common.icalendar_status import icalendar_status

    ok = run_tool("icalendar-check", TextToolRunRequest(
        text="status", options={}))
    assert ok["result"] == icalendar_status()
    assert ok["result"]["engine"] == "icalendar"
    assert set(ok["result"]) == {"engine", "available", "version"}

    rng = random.Random(78)
    for _ in range(50):
        text = rng.choice(["status", " status ", "STATUS", "Status"])
        got = run_tool("icalendar-check", TextToolRunRequest(
            text=text, options={}))["result"]
        assert got == icalendar_status()

    for bad_text, bad_options in [
        ("", {}),
        ("events", {}),
        ("BEGIN:VCALENDAR", {}),
        ("status", {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("icalendar-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
