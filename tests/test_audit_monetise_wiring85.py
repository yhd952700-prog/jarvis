"""Audit-monetise wiring85: nbib-check (biopython) entry.

biopython (Biopython License Agreement) is the declared
MEDLINE/.nbib parsing authority (src/documents/nbib_job.py)
with no daily entry. Paste .nbib and learn its entry counts --
parsed by Bio.Medline, never hand-rolled. Only counts/presence
return; authors, titles, journals and PMID/DOI values never
echo. Unparseable input fails closed 400.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)

EXAMPLE = (
    "PMID- 11111111\n"
    "TI  - Secret Title One\n"
    "AU  - Doe J\n"
    "JT  - Secret Journal\n"
    "PT  - Journal Article\n"
    "AID - 10.1000/secret [doi]\n"
    "\n"
    "PMID- 22222222\n"
    "TI  - Secret Title Two\n"
    "PT  - Review\n"
    "\n"
)


def test_nbib_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "nbib-check" in tools
    tool = tools["nbib-check"]
    assert tool["library"] == "biopython"
    assert tool["licence"] == "Biopython License Agreement"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 156
    assert tool["frontend_entry"]["example_text"]


def test_nbib_check_runs_blind_and_fails_closed():
    ok = run_tool("nbib-check", TextToolRunRequest(
        text=EXAMPLE, options={}))["result"]
    assert ok == {
        "entry_count": 2,
        "journal_count": 1,
        "review_count": 1,
        "has_doi": True,
    }
    assert "Secret" not in str(ok)
    assert "11111111" not in str(ok)
    assert "Doe" not in str(ok)

    rng = random.Random(85)
    for _ in range(50):
        journal = rng.randrange(0, 5)
        review = rng.randrange(0, 4)
        parts = []
        pmid = 30000000
        for _i in range(journal):
            pmid += 1
            parts.append(
                f"PMID- {pmid}\nTI  - T{pmid}\n"
                "PT  - Journal Article\n\n")
        for _i in range(review):
            pmid += 1
            parts.append(
                f"PMID- {pmid}\nTI  - T{pmid}\nPT  - Review\n\n")
        if not parts:
            continue
        got = run_tool("nbib-check", TextToolRunRequest(
            text="".join(parts), options={}))["result"]
        assert got["entry_count"] == journal + review
        assert got["journal_count"] == journal
        assert got["review_count"] == review
        assert got["has_doi"] is False

    for bad_text, bad_options in [
        ("", {}),
        ("not nbib at all", {}),
        ("TI  - No PMID here\n\n", {}),
        (EXAMPLE, {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("nbib-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
