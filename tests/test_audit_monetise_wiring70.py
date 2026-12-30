"""Audit-monetise wiring70: env-check (python-dotenv) entry.

python-dotenv (BSD-3-Clause) single exit src.common.env_file was
library-layer only: .env parsing with no daily entry Hughes could
click. Paste env text, get key names and counts only -- values are
never echoed (secrets stay put). Empty, keyless or extra-options
input fails closed 400; missing library is honest 503 upstream.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_env_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "env-check" in tools
    tool = tools["env-check"]
    assert tool["library"] == "python-dotenv"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 85
    assert tool["frontend_entry"]["example_text"]


def test_env_check_runs_blind_and_fails_closed():
    pytest.importorskip("dotenv")
    from src.common.env_file import parse_env_text

    ok = run_tool("env-check", TextToolRunRequest(
        text="API_KEY=secret123\nexport HOST=example.com\n# note\n",
        options={}))
    assert ok["result"]["keys"] == ["API_KEY", "HOST"]
    assert ok["result"]["key_count"] == 2
    assert "secret123" not in str(ok)
    assert "example.com" not in str(ok)

    rng = random.Random(70)
    for _ in range(50):
        n = rng.randint(1, 6)
        lines = [f"K{i}=v{rng.randint(0, 999)}" for i in range(n)]
        if rng.random() < 0.5:
            lines.append("# comment")
        if rng.random() < 0.5:
            lines.append("BARELINE")
        doc = "\n".join(lines)
        expected = sorted(parse_env_text(doc))
        got = run_tool("env-check", TextToolRunRequest(
            text=doc, options={}))["result"]
        assert got["keys"] == expected
        assert got["key_count"] == len(expected)

    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("# only a comment", {}),
        ("BARELINE", {}),
        ("A=1", {"extra": 1}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("env-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
