"""Audit-monetise wiring56: json5-parse entry.

json5/pyjson5 (Apache-2.0) single exit src.common.json5_parse was
library-layer only (patrol takeover101); Hughes cannot click it.
Priority useful batch from the 155 countdown (given 3 / restricted
19 / pending 133): paste a JSON5 config (comments, unquoted keys,
trailing commas -- VSCode/tsconfig dialect), get strict JSON back.
Garbage, non-finite values and bad options fail closed 400.
"""
import json
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_json5_parse_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "json5-parse" in tools
    tool = tools["json5-parse"]
    assert tool["library"] == "json5"
    assert tool["licence"] == "Apache-2.0"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 71
    assert tool["frontend_entry"]["example_text"]


def test_json5_parse_runs_blind_and_fails_closed():
    pytest.importorskip("json5")
    from src.common.json5_parse import parse_json5

    sample = "{name: 'Jarvis', // comment\n ports: [8080, 9090,], debug: true}"
    ok = run_tool("json5-parse", TextToolRunRequest(
        text=sample, options={}))
    assert ok["result"]["value"] == parse_json5(sample)
    assert ok["result"]["value"] == {
        "name": "Jarvis", "ports": [8080, 9090], "debug": True}
    assert json.loads(ok["result"]["json"]) == ok["result"]["value"]
    assert ok["result"]["type"] == "object"

    rng = random.Random(56)
    for _ in range(50):
        doc = {
            "n": rng.randint(-1000, 1000),
            "s": rng.choice(["alpha", "beta", "贾维斯"]),
            "flags": [rng.random() < 0.5 for _ in range(rng.randint(0, 4))],
        }
        flags = ", ".join("true" if f else "false" for f in doc["flags"])
        text = ("{n: %d, s: '%s', flags: [%s%s],}"
                % (doc["n"], doc["s"], flags, "," if flags else ""))
        got = run_tool("json5-parse", TextToolRunRequest(
            text=text, options={}))
        assert got["result"]["value"] == parse_json5(text) == doc
        assert json.loads(got["result"]["json"]) == doc

    from fastapi import HTTPException
    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("{a:}", {}),
        ("{a: Infinity}", {}),
        ("[NaN]", {}),
        (sample, {"mode": "bogus"}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("json5-parse", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
