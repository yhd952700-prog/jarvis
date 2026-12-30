"""Audit-monetise wiring24: code-complexity entry.

radon (MIT) single exit src.common.code_complexity was library-layer
only (takeover85, test-only reference); Hughes cannot click it.
Priority useful batch from the 155 countdown (given 3 / restricted
19 / pending 133): paste Python source, get per-function cyclomatic
complexity and rank. Invalid input fails closed with 400.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_code_complexity_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "code-complexity" in tools
    tool = tools["code-complexity"]
    assert tool["library"] == "radon"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 47
    assert tool["frontend_entry"]["example_text"]


def test_code_complexity_runs_blind_and_fails_closed():
    pytest.importorskip("radon")
    from src.common.code_complexity import scan_complexity

    src = ("def simple(x):\n    return x + 1\n\n"
           "def branchy(x):\n    if x > 0:\n        return 1\n"
           "    elif x < 0:\n        return -1\n    return 0\n")
    ok = run_tool("code-complexity", TextToolRunRequest(text=src))
    assert ok["result"]["findings"] == scan_complexity({"input.py": src})
    assert ok["result"]["count"] == 2
    assert ok["result"]["max_complexity"] == max(
        f["complexity"] for f in ok["result"]["findings"])

    rng = random.Random(24)
    for _ in range(50):
        branches = rng.randint(0, 8)
        lines = ["def f(x):", "    total = 0"]
        for i in range(branches):
            lines.append(f"    if x > {i}:")
            lines.append(f"        total += {i}")
        lines.append("    return total")
        sample = "\n".join(lines) + "\n"
        got = run_tool("code-complexity",
                       TextToolRunRequest(text=sample))
        assert got["result"]["findings"] == scan_complexity(
            {"input.py": sample})

    from fastapi import HTTPException
    for text in ("", "   ", "def broken(:\n", "if True print(1)"):
        with pytest.raises(HTTPException) as exc:
            run_tool("code-complexity", TextToolRunRequest(text=text))
        assert exc.value.status_code == 400
