"""Audit-monetise wiring37: poly-solve entry.

sympy (BSD-3-Clause) single exit src.common.symbolic_math was
library-layer only (patrol takeover90); Hughes cannot click it.
Priority useful batch from the 155 countdown (given 3 / restricted
19 / pending 133): paste polynomial coefficients highest-degree
first, get exact roots and rational factorisation. Empty/garbage/
zero-leading/degree-over-4 input fails closed 400; expression
strings are never parsed (sympy parse_expr executes code).
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_poly_solve_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "poly-solve" in tools
    tool = tools["poly-solve"]
    assert tool["library"] == "sympy"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 56
    assert tool["frontend_entry"]["example_text"]


def test_poly_solve_runs_blind_and_fails_closed():
    pytest.importorskip("sympy")
    from src.common.symbolic_math import factor_polynomial, solve_polynomial

    ok = run_tool("poly-solve", TextToolRunRequest(
        text="1, 0, -4", options={}))
    assert ok["result"]["coeffs"] == ["1", "0", "-4"]
    assert ok["result"]["roots"] == solve_polynomial([1, 0, -4])
    assert ok["result"]["roots"] == ["-2", "2"]
    assert ok["result"]["factored"] == factor_polynomial([1, 0, -4])

    frac = run_tool("poly-solve", TextToolRunRequest(
        text="1/2 -3/2 1", options={}))
    assert frac["result"]["roots"] == solve_polynomial(["1/2", "-3/2", "1"])

    rng = random.Random(37)
    for _ in range(50):
        degree = rng.randint(1, 3)
        coeffs = [rng.randint(1, 5)] + [
            rng.randint(-9, 9) for _ in range(degree)]
        text = ",".join(str(c) for c in coeffs)
        got = run_tool("poly-solve",
                       TextToolRunRequest(text=text, options={}))
        assert got["result"]["roots"] == solve_polynomial(coeffs)
        assert got["result"]["factored"] == factor_polynomial(coeffs)

    from fastapi import HTTPException
    bad = ["", "   ", "abc", "1,,2", "0, 1, 2", "5", "1,0,0,0,0,0",
           "x**2-4", "1.5, 2", "1/0, 2", "__import__('os')"]
    for text in bad:
        with pytest.raises(HTTPException) as exc:
            run_tool("poly-solve",
                     TextToolRunRequest(text=text, options={}))
        assert exc.value.status_code == 400
