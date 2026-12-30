"""Audit-monetise wiring63: safe-calc (simpleeval) entry.

simpleeval (MIT) single exit src.common.safe_math was library-layer
only; Hughes cannot click it. Priority useful batch from the 155
countdown (given 3 / restricted 19 / pending 133): paste an
arithmetic expression, get the result -- trade quote maths without
hand-rolled eval. Empty, garbage, names, calls, attribute access,
division by zero, power towers and extra options fail closed 400;
a missing library is an honest 503 upstream, never a fake result.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_safe_calc_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "safe-calc" in tools
    tool = tools["safe-calc"]
    assert tool["library"] == "simpleeval"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 78
    assert tool["frontend_entry"]["example_text"]


def test_safe_calc_runs_blind_and_fails_closed():
    pytest.importorskip("simpleeval")
    from src.common.safe_math import evaluate_math_expression

    ok = run_tool("safe-calc", TextToolRunRequest(text="7.19 * 500 + 98"))
    assert ok["result"]["result"] == pytest.approx(3693.0)
    assert ok["result"]["expression"] == "7.19 * 500 + 98"

    rng = random.Random(63)
    for _ in range(50):
        a = rng.randint(1, 999)
        b = rng.randint(1, 99)
        c = rng.randint(2, 9)
        expr = f"({a} + {b}) * {c} / {b} - {a} % {c}"
        got = run_tool("safe-calc", TextToolRunRequest(text=expr))
        assert got["result"]["result"] == pytest.approx(
            evaluate_math_expression(expr, allow_complex=False))

    from fastapi import HTTPException
    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        ("1/0", {}),
        ("9**9**9", {}),
        ("__import__('os')", {}),
        ("x + 1", {}),
        ("(1+2).real", {}),
        ("1 < 2", {}),
        ("True + 1", {}),
        ("1+1", {"extra": True}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("safe-calc", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
