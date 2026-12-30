"""Audit-monetise wiring81: bib-check (bibtexparser) entry.

bibtexparser (MIT) is the declared BibTeX parsing authority
(src/documents/bib_job.py) with no daily entry. Paste BibTeX and
learn its entries -- parsed by bibtexparser, never hand-rolled.
Only key/type/title/year/field names return; author/DOI/URL values
never echo. Unparseable input fails closed 400.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)

EXAMPLE = ("@article{doe2024, title={Hello World}, year={2024}, "
           "author={Doe, Jane}, doi={10.1/secret}}\n"
           "@book{smith2020, title={A Book}, year={2020}}\n")


def test_bib_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "bib-check" in tools
    tool = tools["bib-check"]
    assert tool["library"] == "bibtexparser"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 138
    assert tool["frontend_entry"]["example_text"]


def test_bib_check_runs_blind_and_fails_closed():
    ok = run_tool("bib-check", TextToolRunRequest(
        text=EXAMPLE, options={}))["result"]
    assert ok == {
        "entries": [
            {"key": "doe2024", "entry_type": "article",
             "title": "Hello World", "year": "2024",
             "fields": ["author", "doi", "title", "year"]},
            {"key": "smith2020", "entry_type": "book",
             "title": "A Book", "year": "2020",
             "fields": ["title", "year"]},
        ],
        "entry_count": 2,
    }
    assert "secret" not in str(ok)
    assert "Jane" not in str(ok)

    rng = random.Random(81)
    for _ in range(50):
        count = rng.randrange(1, 6)
        parts = []
        want = []
        for i in range(count):
            year = str(rng.randrange(1990, 2027))
            parts.append(
                f"@misc{{k{i}, title={{T{i}}}, year={{{year}}}}}")
            want.append({"key": f"k{i}", "entry_type": "misc",
                         "title": f"T{i}", "year": year,
                         "fields": ["title", "year"]})
        got = run_tool("bib-check", TextToolRunRequest(
            text="\n".join(parts), options={}))["result"]
        assert got["entries"] == want
        assert got["entry_count"] == count

    for bad_text, bad_options in [
        ("", {}),
        ("not bibtex at all", {}),
        ("@article{broken,", {}),
        ("@comment{only a comment}", {}),
        (EXAMPLE, {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("bib-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
