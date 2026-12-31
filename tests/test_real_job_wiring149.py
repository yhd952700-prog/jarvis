"""Real-job wiring149: dot-path-check entry via jsonpointer single exit.

jsonpointer (BSD-3-Clause) dot-path traversal single exit
src/common/dot_path.py had no daily entry. Paste supplier/buyer JSON
plus options.path (e.g. items.0.price), get found + value; present
null is distinguished from missing (found True vs False), literal
keys containing '/' or '~' resolve literally, strict index shape
(negative/leading-zero indexes read missing, never guessed).
Empty/non-JSON text, missing/non-string path or extra options fail
closed 400; missing library is honest 503 upstream.
"""
import json
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_dot_path_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "dot-path-check" in tools
    tool = tools["dot-path-check"]
    assert tool["library"] == "jsonpointer"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 103
    assert tool["frontend_entry"]["example_text"]


def test_dot_path_check_runs_blind_and_fails_closed():
    pytest.importorskip("jsonpointer")

    doc = {"items": [{"price": 7.19}, {"price": None}],
           "a/b": {"~key": "literal"}}
    text = json.dumps(doc)
    ok = run_tool("dot-path-check", TextToolRunRequest(
        text=text, options={"path": "items.0.price"}))
    assert ok["result"] == {"path": "items.0.price", "found": True,
                            "value": 7.19}
    present_null = run_tool("dot-path-check", TextToolRunRequest(
        text=text, options={"path": "items.1.price"}))["result"]
    assert present_null["found"] is True
    assert present_null["value"] is None
    missing = run_tool("dot-path-check", TextToolRunRequest(
        text=text, options={"path": "items.9.price"}))["result"]
    assert missing["found"] is False
    literal = run_tool("dot-path-check", TextToolRunRequest(
        text=text, options={"path": "a/b.~key"}))["result"]
    assert literal == {"path": "a/b.~key", "found": True,
                       "value": "literal"}

    rng = random.Random(149)
    for _ in range(50):
        rows = [{"qty": rng.randint(0, 9999)}
                for _ in range(rng.randint(1, 20))]
        idx = rng.randrange(len(rows))
        got = run_tool("dot-path-check", TextToolRunRequest(
            text=json.dumps({"rows": rows}),
            options={"path": f"rows.{idx}.qty"}))["result"]
        assert got["found"] is True
        assert got["value"] == rows[idx]["qty"]

    for bad_text, bad_options in [
            ("", {"path": "a"}), ("not json", {"path": "a"}),
            ('{"a": 1}', {}), ('{"a": 1}', {"path": ""}),
            ('{"a": 1}', {"path": 3}),
            ('{"a": 1}', {"path": "a", "x": 1})]:
        with pytest.raises(HTTPException) as exc:
            run_tool("dot-path-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
