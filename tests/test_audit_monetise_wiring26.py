"""Audit-monetise wiring26: json-patch entry.

jsonpatch (BSD-3-Clause) single exit src.common.json_patch was
library-layer only and its own docstring marks the daily entry owed;
Hughes cannot click it. Priority useful batch from the 155 countdown
(given 3 / restricted 19 / pending 133): paste source JSON plus
options.target to make an RFC 6902 patch, or options.patch to apply
one. Invalid input fails closed with 400.
"""
import json
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_json_patch_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "json-patch" in tools
    tool = tools["json-patch"]
    assert tool["library"] == "jsonpatch"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 48
    assert tool["frontend_entry"]["example_text"]


def test_json_patch_runs_blind_and_fails_closed():
    pytest.importorskip("jsonpatch")
    from src.common.json_patch import apply_json_patch, make_json_patch

    source = {"name": "jarvis", "count": 3}
    target = {"name": "jarvis", "count": 4, "ready": True}
    ok = run_tool("json-patch", TextToolRunRequest(
        text=json.dumps(source), options={"target": target}))
    assert ok["result"]["patch"] == make_json_patch(source, target)
    assert ok["result"]["ops"] == len(ok["result"]["patch"])

    applied = run_tool("json-patch", TextToolRunRequest(
        text=json.dumps(source),
        options={"patch": ok["result"]["patch"]}))
    assert applied["result"]["value"] == target
    assert applied["result"]["value"] == apply_json_patch(
        source, ok["result"]["patch"])

    rng = random.Random(26)
    for _ in range(50):
        src = {"n": rng.randint(0, 99), "items": [rng.randint(0, 9)]}
        tgt = {"n": rng.randint(0, 99),
               "items": [rng.randint(0, 9), rng.randint(0, 9)]}
        got = run_tool("json-patch", TextToolRunRequest(
            text=json.dumps(src), options={"target": tgt}))
        assert got["result"]["patch"] == make_json_patch(src, tgt)
        back = run_tool("json-patch", TextToolRunRequest(
            text=json.dumps(src),
            options={"patch": got["result"]["patch"]}))
        assert back["result"]["value"] == tgt

    from fastapi import HTTPException
    bad_calls = [
        ("", {"target": {}}),
        ("not json", {"target": {}}),
        ('{"a": 1}', {}),
        ('{"a": 1}', {"patch": "nope"}),
        ('{"a": 1}', {"patch": [{"op": "remove", "path": "/missing"}]}),
        ('{"a": 1}', {"target": object()}),
    ]
    for text, options in bad_calls:
        with pytest.raises(HTTPException) as exc:
            run_tool("json-patch",
                     TextToolRunRequest(text=text, options=options))
        assert exc.value.status_code == 400
