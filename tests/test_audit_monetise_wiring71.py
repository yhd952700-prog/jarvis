"""Audit-monetise wiring71: header-check (multidict) entry.

multidict (Apache-2.0) single exit src.common.http_headers was
library-layer only: case-insensitive multi-value HTTP headers with
no daily entry Hughes could click. Paste raw header lines, get
names/counts plus duplicate and conflicting names only -- values
are never echoed (Authorization may carry secrets). Empty,
malformed or extra-options input fails closed 400; missing
library is honest 503 upstream.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_header_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "header-check" in tools
    tool = tools["header-check"]
    assert tool["library"] == "multidict"
    assert tool["licence"] == "Apache-2.0"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 86
    assert tool["frontend_entry"]["example_text"]


def test_header_check_runs_blind_and_fails_closed():
    pytest.importorskip("multidict")
    from src.common.http_headers import headers_from_mapping_or_pairs

    ok = run_tool("header-check", TextToolRunRequest(
        text="Host: example.com\nAuthorization: Bearer secret123\n"
             "X-Trace: a\nx-trace: b\nAccept: text/html\n"
             "Accept: text/html\n",
        options={}))
    assert ok["result"]["names"] == [
        "accept", "authorization", "host", "x-trace"]
    assert ok["result"]["header_count"] == 6
    assert ok["result"]["duplicate_names"] == ["accept", "x-trace"]
    assert ok["result"]["conflicting_names"] == ["x-trace"]
    assert "secret123" not in str(ok)
    assert "example.com" not in str(ok)

    rng = random.Random(71)
    pool = ["Host", "Accept", "X-Trace", "Content-Type", "X-Req"]
    for _ in range(50):
        pairs = [(rng.choice(pool), f"v{rng.randint(0, 3)}")
                 for _ in range(rng.randint(1, 8))]
        doc = "\n".join(f"{k}: {v}" for k, v in pairs)
        headers = headers_from_mapping_or_pairs(pairs)
        by_name = {}
        for name, value in headers.items():
            by_name.setdefault(name.lower(), []).append(value)
        got = run_tool("header-check", TextToolRunRequest(
            text=doc, options={}))["result"]
        assert got["names"] == sorted(by_name)
        assert got["header_count"] == len(pairs)
        assert got["duplicate_names"] == sorted(
            n for n, vs in by_name.items() if len(vs) > 1)
        assert got["conflicting_names"] == sorted(
            n for n, vs in by_name.items() if len(set(vs)) > 1)

    for bad_text, bad_options in [
        ("", {}),
        ("   \n  ", {}),
        ("no colon line", {}),
        (": value-without-name", {}),
        ("Bad Name: value", {}),
        ("Host: example.com", {"extra": 1}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("header-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
