"""Sandboxed text-template rendering single exit, backed by Jinja2.

Jinja2 (BSD-3-Clause, Copyright 2007 Pallets) is the sole authority
for rendering caller-supplied text templates (quotation letters,
message drafts) in Jarvis; callers must not hand-roll placeholder
substitution or import jinja2 elsewhere. Reverse field extraction
stays with template_parse -- no dual authority.

Fail-closed shell around upstream pitfalls (probed 2026-12-30,
jinja2 3.1.6): the default environment exposes cycler/joiner/
namespace/range globals whose reprs leak class objects, undefined
names render as empty strings, and a loader would let templates
include files. So: SandboxedEnvironment, StrictUndefined, no
loader, globals cleared, plain-data context only (str/int/float/
bool/None/list/dict, finite floats, no dunder keys), template and
output size caps. Any failure returns None, never partial text.
Daily entry (workbench) is still owed.
"""
from __future__ import annotations

import math
import re
from typing import Any, Optional

__all__ = ["render_template"]

_MAX_TEMPLATE = 100_000
_MAX_OUTPUT = 100_000
_MAX_DEPTH = 8
_MAX_ITEMS = 10_000
_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_env = None


def _get_env():
    global _env
    if _env is None:
        from jinja2 import StrictUndefined
        from jinja2.sandbox import SandboxedEnvironment

        env = SandboxedEnvironment(
            undefined=StrictUndefined, autoescape=False)
        env.globals.clear()
        _env = env
    return _env


def _plain(value: Any, depth: int, budget: list) -> bool:
    budget[0] -= 1
    if budget[0] < 0 or depth > _MAX_DEPTH:
        return False
    if value is None or type(value) in (bool, int):
        return True
    if type(value) is float:
        return math.isfinite(value)
    if type(value) is str:
        return len(value) <= _MAX_OUTPUT
    if type(value) is list:
        return all(_plain(v, depth + 1, budget) for v in value)
    if type(value) is dict:
        return all(
            type(k) is str and bool(_NAME_RE.match(k))
            and _plain(v, depth + 1, budget)
            for k, v in value.items())
    return False


def render_template(template: object, context: object) -> Optional[str]:
    """Render template with plain-data context; None on any failure."""
    if type(template) is not str or not template.strip():
        return None
    if len(template) > _MAX_TEMPLATE:
        return None
    if type(context) is not dict:
        return None
    if not _plain(context, 0, [_MAX_ITEMS]):
        return None
    try:
        out = _get_env().from_string(template).render(context)
    except Exception:
        return None
    if type(out) is not str or len(out) > _MAX_OUTPUT:
        return None
    return out
