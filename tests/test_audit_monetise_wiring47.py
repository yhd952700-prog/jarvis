"""Audit-monetise wiring47: lunar-calendar entry.

borax 4.1.3 (MIT) single exit src.common.lunar_calendar was
library-layer only (patrol takeover96); Hughes cannot click it.
Priority useful batch from the 155 countdown (given 3 / restricted
19 / pending 133): paste a solar date "1996-06-11" to get the lunar
date (options mode=lunar reverses a lunar date, leap=true for a leap
month). Empty/bad/out-of-range dates and bad mode fail closed 400.
"""
import random
from datetime import date, timedelta

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_lunar_calendar_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "lunar-calendar" in tools
    tool = tools["lunar-calendar"]
    assert tool["library"] == "borax"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 62
    assert tool["frontend_entry"]["example_text"]


def test_lunar_calendar_runs_blind_and_fails_closed():
    pytest.importorskip("borax")
    from src.common.lunar_calendar import lunar_to_solar, solar_to_lunar

    ok = run_tool("lunar-calendar", TextToolRunRequest(
        text="1996-06-11", options={}))
    assert ok["result"] == solar_to_lunar(1996, 6, 11)
    assert (ok["result"]["year"], ok["result"]["month"],
            ok["result"]["day"]) == (1996, 4, 26)

    back = run_tool("lunar-calendar", TextToolRunRequest(
        text="1996-04-26", options={"mode": "lunar"}))
    assert back["result"]["solar"] == "1996-06-11"
    assert lunar_to_solar(1996, 4, 26) == (1996, 6, 11)

    rng = random.Random(47)
    base = date(1950, 1, 1)
    for _ in range(50):
        d = base + timedelta(days=rng.randrange(0, 36500))
        got = run_tool("lunar-calendar", TextToolRunRequest(
            text=d.isoformat(), options={}))
        assert got["result"] == solar_to_lunar(d.year, d.month, d.day)
        lunar_text = "%04d-%02d-%02d" % (got["result"]["year"],
                                         got["result"]["month"],
                                         got["result"]["day"])
        rev = run_tool("lunar-calendar", TextToolRunRequest(
            text=lunar_text,
            options={"mode": "lunar", "leap": got["result"]["leap"]}))
        assert rev["result"]["solar"] == d.isoformat()

    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("hello", {}),
        ("1996/06/11", {}),
        ("1996-13-01", {}),
        ("1899-06-11", {}),
        ("2100-06-11", {}),
        ("1996-04-31", {"mode": "lunar"}),
        ("1996-06-11", {"mode": "bogus"}),
        ("1996-06-11", {"mode": "lunar", "leap": "yes"}),
    ]:
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as excinfo:
            run_tool("lunar-calendar", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
