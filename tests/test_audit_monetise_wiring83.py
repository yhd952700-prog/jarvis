"""Audit-monetise wiring83: enw-check (bibliography-io) entry.

bibliography-io (MIT) is the declared EndNote tagged parsing
authority (src/documents/enw_job.py) with no daily entry. Paste
.enw and learn its records -- parsed by bibliography-io, never
hand-rolled. Only type/title/year/field tags return; author/DOI/
URL values never echo. Unparseable input fails closed 400.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)

EXAMPLE = ("%0 Journal Article\n%T Hello World\n%D 2024\n"
           "%A Doe, Jane\n%R 10.1/secret\n\n"
           "%0 Book\n%T A Book\n%D 2020\n")


def test_enw_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "enw-check" in tools
    tool = tools["enw-check"]
    assert tool["library"] == "bibliography-io"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 143
    assert tool["frontend_entry"]["example_text"]


def test_enw_check_runs_blind_and_fails_closed():
    ok = run_tool("enw-check", TextToolRunRequest(
        text=EXAMPLE, options={}))["result"]
    assert ok == {
        "records": [
            {"type": "Journal Article", "title": "Hello World",
             "year": "2024",
             "fields": ["0", "A", "D", "R", "T"]},
            {"type": "Book", "title": "A Book", "year": "2020",
             "fields": ["0", "D", "T"]},
        ],
        "record_count": 2,
    }
    assert "secret" not in str(ok)
    assert "Jane" not in str(ok)

    rng = random.Random(83)
    for _ in range(50):
        count = rng.randrange(1, 6)
        parts = []
        want = []
        for i in range(count):
            year = str(rng.randrange(1990, 2027))
            parts.append(
                f"%0 Journal Article\n%T T{i}\n%D {year}\n")
            want.append({"type": "Journal Article",
                         "title": f"T{i}", "year": year,
                         "fields": ["0", "D", "T"]})
        got = run_tool("enw-check", TextToolRunRequest(
            text="\n".join(parts), options={}))["result"]
        assert got["records"] == want
        assert got["record_count"] == count

    for bad_text, bad_options in [
        ("", {}),
        ("not enw at all", {}),
        ("%T No type here\n%D 2024\n", {}),
        (EXAMPLE, {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("enw-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
