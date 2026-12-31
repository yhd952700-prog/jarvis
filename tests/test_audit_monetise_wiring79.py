"""Audit-monetise wiring79: cron-next (croniter) entry.

croniter (MIT) is the declared cron validity/matching/next-fire
authority with no daily entry. Type a 5-field cron expression and
learn the next fire times (options.base ISO moment, options.count
1-10) -- computed by croniter, never hand-rolled. Malformed input
fails closed 400.
"""
import random
from datetime import datetime, timezone

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)


def test_cron_next_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "cron-next" in tools
    tool = tools["cron-next"]
    assert tool["library"] == "croniter"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 128
    assert tool["frontend_entry"]["example_text"]


def test_cron_next_runs_blind_and_fails_closed():
    from croniter import croniter

    base = "2026-12-30T00:00:00+00:00"
    ok = run_tool("cron-next", TextToolRunRequest(
        text="0 9 * * 1", options={"base": base, "count": 3}))
    assert ok["result"]["next"] == [
        "2027-01-04T09:00:00+00:00",
        "2027-01-11T09:00:00+00:00",
        "2027-01-18T09:00:00+00:00",
    ]

    rng = random.Random(79)
    moment = datetime(2026, 12, 30, tzinfo=timezone.utc)
    for _ in range(50):
        minute = rng.randrange(60)
        hour = rng.randrange(24)
        expr = f"{minute} {hour} * * *"
        got = run_tool("cron-next", TextToolRunRequest(
            text=expr, options={"base": base, "count": 2}))["result"]
        it = croniter(expr, moment)
        want = [it.get_next(datetime).isoformat() for _ in range(2)]
        assert got["next"] == want
        assert got["expression"] == expr

    for bad_text, bad_options in [
        ("", {}),
        ("61 * * * *", {}),
        ("0 9 * *", {}),
        ("0 9 * * 1", {"count": 0}),
        ("0 9 * * 1", {"count": 11}),
        ("0 9 * * 1", {"count": "3"}),
        ("0 9 * * 1", {"base": "not-a-date"}),
        ("0 9 * * 1", {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("cron-next", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
