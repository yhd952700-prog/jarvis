"""Audit-monetise wiring82: ris-check (rispy) entry.

rispy (MIT) is the declared RIS citation parsing authority
(src/documents/ris_job.py) with no daily entry. Paste RIS and
learn its records -- parsed by rispy, never hand-rolled.
Only type/title/year/field names return; author/DOI/URL values
never echo. Unparseable input fails closed 400.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)

EXAMPLE = ("TY  - JOUR\nTI  - Hello World\nPY  - 2024\n"
           "AU  - Doe, Jane\nDO  - 10.1/secret\nER  - \n"
           "TY  - BOOK\nTI  - A Book\nY1  - 2020\nER  - \n")


def test_ris_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "ris-check" in tools
    tool = tools["ris-check"]
    assert tool["library"] == "rispy"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 142
    assert tool["frontend_entry"]["example_text"]


def test_ris_check_runs_blind_and_fails_closed():
    ok = run_tool("ris-check", TextToolRunRequest(
        text=EXAMPLE, options={}))["result"]
    assert ok == {
        "records": [
            {"type_of_reference": "JOUR", "title": "Hello World",
             "year": "2024",
             "fields": ["authors", "doi", "title",
                        "type_of_reference", "year"]},
            {"type_of_reference": "BOOK", "title": "A Book",
             "year": "2020",
             "fields": ["publication_year", "title",
                        "type_of_reference"]},
        ],
        "record_count": 2,
    }
    assert "secret" not in str(ok)
    assert "Jane" not in str(ok)

    rng = random.Random(82)
    for _ in range(50):
        count = rng.randrange(1, 6)
        parts = []
        want = []
        for i in range(count):
            year = str(rng.randrange(1990, 2027))
            parts.append(
                f"TY  - JOUR\nTI  - T{i}\nPY  - {year}\nER  - \n")
            want.append({"type_of_reference": "JOUR",
                         "title": f"T{i}", "year": year,
                         "fields": ["title", "type_of_reference",
                                    "year"]})
        got = run_tool("ris-check", TextToolRunRequest(
            text="".join(parts), options={}))["result"]
        assert got["records"] == want
        assert got["record_count"] == count

    for bad_text, bad_options in [
        ("", {}),
        ("not ris at all", {}),
        ("TY  - JOUR\nTI  - broken\n", {}),
        (EXAMPLE, {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("ris-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
