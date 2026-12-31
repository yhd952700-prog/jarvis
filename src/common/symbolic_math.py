"""Exact polynomial solving/factoring via sympy (BSD-3-Clause).

Single exit point: exact roots and rational factorisation of a
polynomial delegate to the mature ``sympy`` library (BSD-3-Clause,
Copyright 2006-2023 SymPy Development Team; transitive mpmath BSD)
instead of hand-written quadratic/cubic formulas at call sites.
Added 2026-12-30 patrol takeover90; verified by real install/run
(1.14.0 isolated target, LICENSE read). Arithmetic evaluation stays
with simpleeval (``safe_math``); this exit is symbolic only, no dual
authority.

Fail-closed pitfall measured upstream and blocked here: sympy's
``parse_expr`` executes arbitrary Python (``__import__`` probe ran),
so this exit never parses expression strings -- it accepts only
structured coefficients (ints or ``p/q`` rational strings, degree
1..4, bounded magnitude) and builds the polynomial itself. Garbage,
oversized coefficients, degree above 4 (radical output explodes),
or an over-long exact result return None, never a guess or partial.
"""
from __future__ import annotations

import re

_MAX_COEFF = 10**6
_MAX_OUT = 2000
_RATIONAL_RE = re.compile(r"^[+-]?\d+(?:/\d+)?$")


def _coefficients(coeffs: object):
    """Validated sympy Rational coefficients, or None."""
    if type(coeffs) not in (list, tuple) or not 2 <= len(coeffs) <= 5:
        return None
    try:
        from sympy import Rational
    except Exception:
        return None
    out = []
    for value in coeffs:
        if type(value) is int:
            if abs(value) > _MAX_COEFF:
                return None
            out.append(Rational(value))
        elif type(value) is str and _RATIONAL_RE.match(value.strip()):
            try:
                rational = Rational(value.strip())
            except Exception:
                return None
            if (
                abs(int(rational.p)) > _MAX_COEFF
                or abs(int(rational.q)) > _MAX_COEFF
            ):
                return None
            out.append(rational)
        else:
            return None
    if out[0] == 0:
        return None
    return out


def _polynomial(coeffs: object):
    """(sympy module, symbol, expression) or None."""
    values = _coefficients(coeffs)
    if values is None:
        return None
    try:
        import sympy

        x = sympy.symbols("x")
        degree = len(values) - 1
        expr = sum(
            coeff * x ** (degree - index)
            for index, coeff in enumerate(values)
        )
    except Exception:
        return None
    return sympy, x, expr


def solve_polynomial(coeffs: object) -> list[str] | None:
    """Exact roots (with multiplicity) of a degree 1..4 polynomial.

    ``coeffs`` are highest-degree first, e.g. ``[1, 0, -4]`` for
    x**2 - 4. Returns exact root strings sorted by real then
    imaginary part, or None for garbage/oversized input.
    """
    built = _polynomial(coeffs)
    if built is None:
        return None
    sympy, x, expr = built
    try:
        found = sympy.roots(expr, x)
        roots = []
        for root, multiplicity in found.items():
            roots.extend([root] * int(multiplicity))
        roots.sort(
            key=lambda root: (
                float(sympy.re(root.evalf())),
                float(sympy.im(root.evalf())),
            )
        )
        rendered = [str(root) for root in roots]
    except Exception:
        return None
    if not rendered or sum(len(item) for item in rendered) > _MAX_OUT:
        return None
    return rendered


def factor_polynomial(coeffs: object) -> str | None:
    """Rational factorisation string, or None for garbage input."""
    built = _polynomial(coeffs)
    if built is None:
        return None
    sympy, _x, expr = built
    try:
        rendered = str(sympy.factor(expr))
    except Exception:
        return None
    if not rendered or len(rendered) > _MAX_OUT:
        return None
    return rendered
