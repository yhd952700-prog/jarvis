"""Face1 cachetools frontend entry (reliability-ed6d7414c700).

Face1 swapped BoundedTtlDict storage to cachetools.TTLCache, but
Hughes could not click that chain (QG P2-3 entry debt). The
generic tools panel lists GET /v1/text-tools/catalog dynamically
(frontend/src/workbench/tools-run-island.tsx), so a catalog entry
with a runnable example + runner is the clickable surface; no UI
file is touched. The run simulates on an isolated fake clock via
the same BoundedTtlDict; no real adapter cache is touched.
Absent cachetools must be honest 503, never fake green.
"""
import sys

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)

GOOD = {"ttl_seconds": 60, "advance_seconds": 61, "max_entries": 10}


def test_ttl_cache_check_clickable_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    tool = tools["ttl-cache-check"]
    assert tool["library"] == "cachetools"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    entry = tool["frontend_entry"]
    assert entry["endpoint"] == "/v1/text-tools/run/ttl-cache-check"
    assert entry["example_text"] == "supplier,price"
    assert entry["example_options"] == GOOD
    assert catalog["api_pending"] == 0
    assert catalog["frontend_connected"] == catalog["total"]


def test_ttl_cache_check_true_run_expiry_and_survival():
    pytest.importorskip("cachetools")
    expired = run_tool("ttl-cache-check", TextToolRunRequest(
        text="supplier,price", options=dict(GOOD)))["result"]
    assert expired["engine"] == \
        "cachetools.TTLCache via BoundedTtlDict"
    assert expired["present_before_advance"] == ["supplier", "price"]
    assert expired["alive_after_advance"] == []
    assert expired["gone_after_advance"] == ["supplier", "price"]

    alive = run_tool("ttl-cache-check", TextToolRunRequest(
        text="supplier,price",
        options={**GOOD, "advance_seconds": 59}))["result"]
    assert alive["alive_after_advance"] == ["supplier", "price"]
    assert alive["gone_after_advance"] == []

    # Capacity eviction is upstream cachetools behaviour too.
    capped = run_tool("ttl-cache-check", TextToolRunRequest(
        text="a,b,c",
        options={"ttl_seconds": 60, "advance_seconds": 0,
                 "max_entries": 2}))["result"]
    assert capped["present_before_advance"] == ["b", "c"]
    assert capped["alive_after_advance"] == ["b", "c"]


def test_ttl_cache_check_fails_closed():
    pytest.importorskip("cachetools")
    bad = [
        ("", GOOD), ("a,,b", GOOD), ("x" * 65, GOOD),
        ("a", {}), ("a", {**GOOD, "x": 1}),
        ("a", {**GOOD, "ttl_seconds": 0}),
        ("a", {**GOOD, "ttl_seconds": True}),
        ("a", {**GOOD, "ttl_seconds": "60"}),
        ("a", {**GOOD, "advance_seconds": -1}),
        ("a", {**GOOD, "max_entries": 0}),
        ("a", {**GOOD, "max_entries": True}),
        ("a", {**GOOD, "max_entries": 1001}),
    ]
    for text, options in bad:
        with pytest.raises(HTTPException) as exc:
            run_tool("ttl-cache-check", TextToolRunRequest(
                text=text, options=options))
        assert exc.value.status_code == 400, (text, options)


def test_ttl_cache_check_absent_library_honest_503(monkeypatch):
    monkeypatch.setitem(sys.modules, "cachetools", None)
    with pytest.raises(HTTPException) as exc:
        run_tool("ttl-cache-check", TextToolRunRequest(
            text="supplier,price", options=dict(GOOD)))
    assert exc.value.status_code == 503
