"""Audit-monetise wiring74: path-glob-check (wcmatch) entry.

wcmatch (MIT) single exit src.common.path_glob had no daily entry.
Paste JSON {"path": ..., "patterns": [...]} and learn whether the
relative path is covered by protected-path glob patterns, before
deleting/moving files. Malformed input fails closed 400; missing
library is honest 503 upstream.
"""
import json
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_path_glob_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "path-glob-check" in tools
    tool = tools["path-glob-check"]
    assert tool["library"] == "wcmatch"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 98
    assert tool["frontend_entry"]["example_text"]


def test_path_glob_check_runs_blind_and_fails_closed():
    pytest.importorskip("wcmatch")
    from src.common.path_glob import protected_path_match

    ok = run_tool("path-glob-check", TextToolRunRequest(
        text='{"path": "data/state.db", "patterns": ["data/**", "*.pem"]}',
        options={}))
    assert ok["result"] == {"path": "data/state.db", "patterns": 2,
                            "protected": True}
    no = run_tool("path-glob-check", TextToolRunRequest(
        text='{"path": "notes/readme.txt", "patterns": ["data/**"]}',
        options={}))
    assert no["result"]["protected"] is False

    rng = random.Random(74)
    paths = ["data/state.db", "src/main.py", "config/.env",
             "DATA/CERT.PEM", "notes/a.txt", "secrets/key.pem"]
    pattern_sets = [["data/**"], ["*.pem"], [".env"], ["src/*.py"],
                    ["data", "*.pem"], ["notes/**"]]
    for _ in range(50):
        path = rng.choice(paths)
        patterns = rng.choice(pattern_sets)
        got = run_tool("path-glob-check", TextToolRunRequest(
            text=json.dumps({"path": path, "patterns": patterns}),
            options={}))["result"]
        assert got["protected"] is protected_path_match(path, patterns)
        assert got["patterns"] == len(patterns)

    for bad_text, bad_options in [
        ("", {}),
        ("not json", {}),
        ('{"path": "data/x.db"}', {}),
        ('{"path": "", "patterns": ["data/**"]}', {}),
        ('{"path": "/etc/passwd", "patterns": ["data/**"]}', {}),
        ('{"path": "data/x.db", "patterns": []}', {}),
        ('{"path": "data/x.db", "patterns": "data/**"}', {}),
        ('{"path": "data/x.db", "patterns": [1]}', {}),
        ('{"path": "data/x.db", "patterns": ["data/**"]}', {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("path-glob-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
