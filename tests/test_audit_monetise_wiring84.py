"""Audit-monetise wiring84: ged-check (gedcom7) entry.

gedcom7 (MIT) is the declared GEDCOM parsing authority
(src/documents/ged_job.py) with no daily entry. Paste .ged and
learn its record counts -- parsed by gedcom7, never hand-rolled.
Only counts/presence return; names, dates, places and source
values never echo. Unparseable input fails closed 400.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)

EXAMPLE = ("0 HEAD\n1 GEDC\n2 VERS 7.0\n"
           "0 @I1@ INDI\n1 NAME Jane /Doe/\n1 BIRT\n"
           "2 DATE 1 JAN 1990\n"
           "0 @I2@ INDI\n1 NAME John /Smith/\n"
           "0 @F1@ FAM\n1 MARR\n2 DATE 2 FEB 2015\n"
           "0 @S1@ SOUR\n1 TITL Secret Source\n"
           "0 TRLR\n")


def test_ged_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "ged-check" in tools
    tool = tools["ged-check"]
    assert tool["library"] == "gedcom7"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 150
    assert tool["frontend_entry"]["example_text"]


def test_ged_check_runs_blind_and_fails_closed():
    ok = run_tool("ged-check", TextToolRunRequest(
        text=EXAMPLE, options={}))["result"]
    assert ok == {
        "record_count": 6,
        "individual_count": 2,
        "family_count": 1,
        "source_count": 1,
        "has_birth": True,
        "has_marriage": True,
    }
    assert "Jane" not in str(ok)
    assert "Secret" not in str(ok)
    assert "1990" not in str(ok)

    rng = random.Random(84)
    for _ in range(50):
        indi = rng.randrange(0, 6)
        fam = rng.randrange(0, 4)
        sour = rng.randrange(0, 3)
        parts = ["0 HEAD\n1 GEDC\n2 VERS 7.0\n"]
        for i in range(indi):
            parts.append(f"0 @I{i}@ INDI\n1 NAME Person{i} /X/\n")
        for i in range(fam):
            parts.append(f"0 @F{i}@ FAM\n")
        for i in range(sour):
            parts.append(f"0 @S{i}@ SOUR\n1 TITL T{i}\n")
        parts.append("0 TRLR\n")
        got = run_tool("ged-check", TextToolRunRequest(
            text="".join(parts), options={}))["result"]
        assert got["individual_count"] == indi
        assert got["family_count"] == fam
        assert got["source_count"] == sour
        assert got["record_count"] == 2 + indi + fam + sour
        assert got["has_birth"] is False
        assert got["has_marriage"] is False

    for bad_text, bad_options in [
        ("", {}),
        ("not ged at all", {}),
        ("0 INDI\n0 TRLR\n", {}),
        (EXAMPLE, {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("ged-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
