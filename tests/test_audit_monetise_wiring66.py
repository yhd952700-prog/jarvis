"""Audit-monetise wiring66: nested-extract (glom) entry.

glom (BSD-3-Clause) single exit src.common.nested_extract was
library-layer only (patrol installed it, Hughes cannot click it).
Priority useful batch from the 155 countdown (given 3 / restricted 19
/ pending 133): paste JSON, options.path like items.*.price extracts
nested fields -- supplier API payloads Hughes handles daily. Empty or
invalid JSON, missing/blank/non-string path, extra options and a path
that does not exist fail closed 400 (a present null value is a real
result, not a miss); a missing library is an honest 503 upstream,
never a fake result.
"""
import json
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_nested_extract_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "nested-extract" in tools
    tool = tools["nested-extract"]
    assert tool["library"] == "glom"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 81
    assert tool["frontend_entry"]["example_text"]


def test_nested_extract_runs_blind_and_fails_closed():
    pytest.importorskip("glom")
    from src.common.nested_extract import extract_path

    ok = run_tool("nested-extract", TextToolRunRequest(
        text='{"items": [{"price": 7.19}, {"price": 8.5}]}',
        options={"path": "items.*.price"}))
    assert ok["result"]["value"] == [7.19, 8.5]
    assert ok["result"]["path"] == "items.*.price"
    # Present null is a real result, not a miss.
    null_ok = run_tool("nested-extract", TextToolRunRequest(
        text='{"a": null}', options={"path": "a"}))
    assert null_ok["result"]["value"] is None

    rng = random.Random(66)
    for _ in range(50):
        n = rng.randint(1, 6)
        prices = [round(rng.uniform(0, 1000), 2) for _ in range(n)]
        doc = {"order": {"id": rng.randint(1, 9999),
                         "lines": [{"price": p, "qty": rng.randint(1, 9)}
                                   for p in prices]},
               "note": rng.choice(["x", None, "报价"])}
        path = rng.choice(["order.lines.*.price", "order.id", "note",
                           "order.lines.0.qty", "order.missing.deep"])
        expected = extract_path(doc, path, default="__MISSING__")
        if expected == "__MISSING__":
            from fastapi import HTTPException
            with pytest.raises(HTTPException) as excinfo:
                run_tool("nested-extract", TextToolRunRequest(
                    text=json.dumps(doc), options={"path": path}))
            assert excinfo.value.status_code == 400
            continue
        got = run_tool("nested-extract", TextToolRunRequest(
            text=json.dumps(doc), options={"path": path}))
        assert got["result"]["value"] == expected

    from fastapi import HTTPException
    good = {"path": "a.b"}
    for bad_text, bad_options in [
        ("", good),
        ("not json", good),
        ('{"a": {"b": 1}}', {}),
        ('{"a": {"b": 1}}', {"path": ""}),
        ('{"a": {"b": 1}}', {"path": "   "}),
        ('{"a": {"b": 1}}', {"path": 42}),
        ('{"a": {"b": 1}}', {"path": "a.zzz"}),
        ('{"a": {"b": 1}}', {**good, "extra": True}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("nested-extract", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
