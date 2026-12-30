"""LaTeX to MathML single exit, backed by latex2mathml.

latex2mathml (MIT, locked 3.81.1, formerly only a docling-core
transitive dependency with zero src import and no daily entry) is
the sole authority for LaTeX-math to MathML conversion; callers
must not hand-roll TeX parsing or import latex2mathml elsewhere.
Symbolic algebra stays sympy (src/common/symbolic_math) -- a
different job, no dual authority. patrol-entry-wiring11 lands
this exit plus the text-tools ``latex-mathml`` entry
(real-backend cutover still owed).

Fail-closed: input must be bounded non-empty text; garbage or
unknown commands return None, never raise. Missing library
raises ImportError upstream (honest 503), never a hand-rolled
fallback.
"""
from __future__ import annotations

from typing import Optional

_MAX_LATEX_LEN = 10000

__all__ = ["convert_latex_to_mathml"]


def convert_latex_to_mathml(text: object) -> Optional[str]:
    """Convert one LaTeX math expression to MathML, or None.

    Bounded non-empty single expression only; the upstream
    converter's own errors (unknown command, empty token
    stream) read as None so callers fail closed with 400.
    """
    if not isinstance(text, str):
        return None
    stripped = text.strip()
    if not stripped or len(stripped) > _MAX_LATEX_LEN:
        return None
    if any(ord(ch) < 32 and ch not in "\t\n" for ch in stripped):
        return None

    from latex2mathml.converter import convert

    try:
        mathml = convert(stripped)
    except Exception:  # noqa: BLE001 - upstream parse refusal
        return None
    if not isinstance(mathml, str) or not mathml.startswith("<math "):
        return None
    return mathml
