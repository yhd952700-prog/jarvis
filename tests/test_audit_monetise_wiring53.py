"""Audit-monetise wiring53: china-workday entry.

chinese-calendar (MIT) single exit src.common.china_workday was
library-layer only (patrol takeover100); Hughes cannot click it.
Priority useful batch from the 155 countdown (given 3 / restricted
19 / pending 133): paste a date, get China statutory workday /
holiday / in-lieu (调休) detail. Garbage, out-of-range years and
bad options fail closed 400.
"""
import datetime
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_china_workday_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "china-workday" in tools
    tool = tools["china-workday"]
    assert tool["library"] == "chinese-calendar"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 68
    assert tool["frontend_entry"]["example_text"]


def test_china_workday_runs_blind_and_fails_closed():
    pytest.importorskip("chinese_calendar")
    from src.common.china_workday import china_workday_detail

    ok = run_tool("china-workday", TextToolRunRequest(
        text="2026-02-14", options={}))
    assert ok["result"]["date"] == "2026-02-14"
    assert ok["result"]["workday"] is True  # 周六调休上班
    assert ok["result"]["weekday"] == 5

    holiday = run_tool("china-workday", TextToolRunRequest(
        text="2026-10-01", options={}))
    assert holiday["result"]["workday"] is False
    assert holiday["result"]["holiday"] is True
    assert holiday["result"]["holiday_name"] == "National Day"

    rng = random.Random(53)
    base = datetime.date(2004, 1, 1)
    for _ in range(50):
        day = base + datetime.timedelta(days=rng.randint(0, 8000))
        if day.year > 2027:
            continue
        got = run_tool("china-workday", TextToolRunRequest(
            text=day.isoformat(), options={}))
        detail = china_workday_detail(day)
        assert detail is not None
        assert got["result"]["workday"] == detail["workday"]
        assert got["result"]["holiday"] == detail["holiday"]
        assert got["result"]["in_lieu"] == detail["in_lieu"]

    from fastapi import HTTPException
    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("not-a-date", {}),
        ("2026-13-01", {}),
        ("2003-01-01", {}),
        ("2028-06-01", {}),
        ("2026-02-14", {"mode": "bogus"}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("china-workday", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
