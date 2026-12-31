"""Audit-monetise wiring30: semver-compare entry.

semver (BSD-3-Clause) single exit src.common.semver_compare was
library-layer only; Hughes cannot click it. Priority useful batch
from the 155 countdown (given 3 / restricted 19 / pending 133):
paste a strict SemVer, options.other compares precedence. Invalid
input fails closed with 400.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_semver_compare_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "semver-compare" in tools
    tool = tools["semver-compare"]
    assert tool["library"] == "semver"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 51
    assert tool["frontend_entry"]["example_text"]


def test_semver_compare_runs_blind_and_fails_closed():
    pytest.importorskip("semver")
    from src.common.semver_compare import compare_semver, parse_semver

    ok = run_tool("semver-compare", TextToolRunRequest(
        text="2.0.0", options={"other": "1.9.9"}))
    assert ok["result"]["parts"] == parse_semver("2.0.0")
    assert ok["result"]["comparison"] == 1
    assert ok["result"]["newer"] == "2.0.0"

    solo = run_tool("semver-compare", TextToolRunRequest(
        text="1.0.0-alpha.1+build5", options={}))
    assert solo["result"]["parts"]["prerelease"] == "alpha.1"
    assert solo["result"]["parts"]["build"] == "build5"
    assert solo["result"]["comparison"] is None

    rng = random.Random(30)
    for _ in range(50):
        def ver():
            v = "%d.%d.%d" % (rng.randint(0, 9), rng.randint(0, 20),
                              rng.randint(0, 20))
            if rng.random() < 0.3:
                v += "-rc.%d" % rng.randint(1, 5)
            return v
        a, b = ver(), ver()
        got = run_tool("semver-compare", TextToolRunRequest(
            text=a, options={"other": b}))
        assert got["result"]["parts"] == parse_semver(a)
        assert got["result"]["comparison"] == compare_semver(a, b)

    from fastapi import HTTPException
    bad_calls = [
        ("", {}),
        ("   ", {}),
        ("v1.2.3", {}),
        ("1.2", {}),
        ("01.2.3", {}),
        ("1.2.3", {"other": "v2.0.0"}),
        ("1.2.3", {"other": 123}),
        ("1.2.3", {"other": ""}),
    ]
    for bad_text, options in bad_calls:
        with pytest.raises(HTTPException) as exc:
            run_tool("semver-compare",
                     TextToolRunRequest(text=bad_text, options=options))
        assert exc.value.status_code == 400
