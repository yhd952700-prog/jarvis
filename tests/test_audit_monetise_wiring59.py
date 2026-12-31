"""Audit-monetise wiring59: natural-date entry.

dateparser (BSD-3-Clause) single exit src.common.date_natural was
library-layer only; Hughes cannot click it. Priority useful batch
from the 155 countdown (given 3 / restricted 19 / pending 133):
type 明天 / 3 days ago, get a concrete date. Garbage/empty/bad
base/extra options fail closed 400.
"""
import random
from datetime import datetime, timedelta

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_natural_date_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "natural-date" in tools
    tool = tools["natural-date"]
    assert tool["library"] == "dateparser"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 74
    assert tool["frontend_entry"]["example_text"]


def test_natural_date_runs_blind_and_fails_closed():
    pytest.importorskip("dateparser")
    from src.common.date_natural import parse_natural_date

    base = datetime(2026, 12, 30, 9, 0)
    ok = run_tool("natural-date", TextToolRunRequest(
        text="明天", options={"base": base.isoformat()}))
    assert ok["result"]["datetime"] == parse_natural_date(
        "明天", base=base).isoformat()
    assert ok["result"]["date"] == "2026-12-31"

    rng = random.Random(59)
    for _ in range(50):
        days = rng.randint(1, 365)
        text = "%d days ago" % days
        got = run_tool("natural-date", TextToolRunRequest(
            text=text, options={"base": base.isoformat()}))
        assert got["result"]["datetime"] == (
            base - timedelta(days=days)).isoformat()
        assert got["result"]["datetime"] == parse_natural_date(
            text, base=base).isoformat()

    from fastapi import HTTPException
    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("garbage!!!", {"base": base.isoformat()}),
        ("x" * 201, {"base": base.isoformat()}),
        ("明天", {"base": "not-a-date"}),
        ("明天", {"base": 123}),
        ("明天", {"extra": True}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("natural-date", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
