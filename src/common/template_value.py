"""Template judgement sole authority (template-check 2026-12-27).

Residual template surfaces took tampered shapes straight into
``str.format``: the external draft template was only validated
at configure time (and via ``str()`` coercion, so container/int
templates were stored raw), a huge format-spec width passed
validation and padded the outbound draft unbounded, and a
tampered profile template crashed rendering or leaked attribute
access (``{name.__class__}``); error message templates crashed
on a container template or bad spec, echoed container kwargs
via repr (secret fields included), allowed attribute access,
and padded unbounded. Garbage now fails closed: only bounded
real template text with plain named fields, no conversion,
bounded format specs, and scalar values render. Scalar
judgement delegates to ``render_value.render_scalar``.
Org/routine/solution templates (TS judgement), Brevo templates
(mail_value) and WhatsApp template messages (channel_value)
already judged, not redone.
"""
from __future__ import annotations

import re
import string
from typing import Any, Mapping, Optional, Sequence

from .principal_names import principal_or_none
from .render_value import render_scalar
from .restart_value import judged_flag

__all__ = [
    "MAX_SPEC_WIDTH",
    "MAX_TEMPLATE_CHARS",
    "judged_template",
    "render_judged_template",
    "template_flag",
    "template_key_or_empty",
    "template_owner_or_empty",
    "template_routine_id_or_none",
]

MAX_TEMPLATE_CHARS = 20000
MAX_SPEC_WIDTH = 2000
MAX_RENDERED_CHARS = 50000
_FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_SPEC = re.compile(r"^[<>^=]?\d{0,5}(?:\.\d{1,5})?[sdf%exXobc]?$")


def judged_template(value: Any, allowed: Optional[Sequence[str]] = None,
                    max_chars: int = 5000) -> Optional[str]:
    """Bounded real template with plain fields only; garbage None."""
    if type(max_chars) is not int:
        return None
    if type(value) is not str or len(value) > min(
            max_chars, MAX_TEMPLATE_CHARS):
        return None
    try:
        parsed = list(string.Formatter().parse(value))
    except ValueError:
        return None
    for _lit, field, spec, conversion in parsed:
        if field is None:
            continue
        if conversion or not _FIELD.match(field):
            return None
        if allowed is not None and field not in allowed:
            return None
        spec = spec or ""
        if "{" in spec or "}" in spec or len(spec) > 12 \
                or not _SPEC.match(spec):
            return None
        for number in re.findall(r"\d+", spec):
            if int(number) > MAX_SPEC_WIDTH:
                return None
    return value


def render_judged_template(
        value: Any, values: Mapping[str, Any],
        allowed: Optional[Sequence[str]] = None,
        max_chars: int = 5000) -> Optional[str]:
    """Render a judged template with scalar values; garbage None.

    Missing fields, container/bool/NaN values (rendered empty by
    the scalar authority) never crash or echo; output is capped.
    """
    template = judged_template(value, allowed, max_chars)
    if template is None or type(values) is not dict:
        return None
    fields = {field for _lit, field, _spec, _conv
              in string.Formatter().parse(template) if field}
    if not fields.issubset(values.keys()):
        return None
    judged = {field: render_scalar(values[field]) for field in fields}
    try:
        rendered = template.format(**judged)
    except (ValueError, KeyError, IndexError):
        return None
    if len(rendered) > MAX_RENDERED_CHARS:
        return None
    return rendered


def template_key_or_empty(value: Any) -> str:
    """Bounded single-token template id; containers/garbage empty."""
    if type(value) is not str:
        return ""
    key = value.strip()
    if not key or len(key) > 128 or any(c.isspace() for c in key):
        return ""
    return key


def template_owner_or_empty(value: Any) -> str:
    """Judged principal for template ownership; garbage empty."""
    return principal_or_none(value) or ""


def template_flag(value: Any) -> bool:
    """Only a real True enables a template (delegates judged_flag)."""
    return judged_flag(value)


def template_routine_id_or_none(value: Any) -> Optional[str]:
    """Bounded routine id from a stored row; garbage None."""
    key = template_key_or_empty(value)
    return key or None
