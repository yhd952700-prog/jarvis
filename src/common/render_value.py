"""Render judgement sole authority (render-check 2026-12-27).

Residual render surfaces took tampered shapes straight into
rendered output: workflow template rendering crashed on a
container template and echoed container values via ``str()``
repr (secret fields included) unbounded; skill-prompt rendering
crashed on garbage budget/rows, let a huge budget blow past the
skill text cap, read ``enabled="false"`` as enabled, and rode a
container skill name (secret included) into the injection block;
desktop startup/status rendering crashed on a garbage payload,
rode container stage/elapsed into the label, and read
``running="false"`` with a healthy payload as running. Garbage
now fails closed: only bounded real text/scalars render, only
real True enables/runs, budgets are judged and capped, nothing
echoes. Text judgement delegates to ``show_value.display_text``.
"""
from __future__ import annotations

import math
from typing import Any, Mapping

from .show_value import display_text, mapping_or_empty

__all__ = [
    "MAX_RENDER_CHARS",
    "judged_budget",
    "mapping_or_empty",
    "render_flag",
    "render_name",
    "render_rows",
    "render_scalar",
    "render_template",
]

MAX_RENDER_CHARS = 20000
MAX_BUDGET = 8000


def render_template(value: Any) -> str:
    """Real bounded template text only; garbage renders empty."""
    if not isinstance(value, str) or len(value) > MAX_RENDER_CHARS:
        return ""
    return value


def render_scalar(value: Any) -> str:
    """Bounded scalar for template substitution; containers empty.

    Dict/list reprs (secret fields included), bool, NaN/inf and
    unbounded text never ride into rendered instructions.
    """
    if isinstance(value, str):
        return value[:MAX_RENDER_CHARS]
    if isinstance(value, bool) or value is None:
        return ""
    if isinstance(value, int):
        return str(value) if abs(value) <= 10**18 else ""
    if isinstance(value, float):
        return repr(value) if math.isfinite(value) else ""
    return ""


def judged_budget(value: Any, default: int = MAX_BUDGET) -> int:
    """Real int budget clamped [0, MAX_BUDGET]; garbage default."""
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return max(0, min(value, MAX_BUDGET))


def render_rows(value: Any) -> list:
    """Real sequence of mapping rows only; bare text is no rows."""
    if isinstance(value, (str, bytes)) or not isinstance(value, (list, tuple)):
        return []
    return [row for row in value if isinstance(row, Mapping)]


def render_flag(value: Any) -> bool:
    """Only real True enables/runs; ``"false"`` never does."""
    return value is True


def render_name(value: Any, fallback: str = "未命名技能") -> str:
    """Bounded real display name; container repr never rides."""
    text = display_text(value, 80).replace("<", "").replace(">", "").strip()
    return text or fallback
