"""Residual context shape judgement sole authority (context-check 2026-12-27).

Judges the remaining context faces only: request-origin context
(``request_context``; origin-check covered HTTP Origin, not this) and
personal-profile context (``personal_context``). Before this, a
container IP crashed ``mask_ip`` while ``999.999.999.999``/``a.b.c.d``
masked as if real, an unknown channel plus a container device id
(secret included) rode into audit details, a garbage origin object
crashed ``origin_details``, container principal/key crashed profile
writes with ProgrammingError, secret-dict and 100k-char values rode
``summarize`` into the system prompt, garbage limits crashed or
sliced backwards, an empty suggest query matched everything, and one
bad-JSON stock row crashed the whole profile. Nested-value cleaning
delegates to ``log_value.judged_jsonable``.

Profile-check-b 2026-12-27: string values kept newlines/bidi
verbatim into ``summarize`` (the system-prompt text, so a fact
value could forge a fake system line), lone surrogates crashed
sqlite encoding, and judged text accepted bidi/surrogates.
Single-line judgement delegates to ``profile_value`` (sole
authority); profile values are prompt-safe single lines.
"""
from __future__ import annotations

import ipaddress
import json
import math
from typing import Any, Optional

from .log_value import judged_jsonable
from .profile_value import judge_single_line, single_line_for_prompt

MAX_PRINCIPAL_CHARS = 256
MAX_KEY_CHARS = 256
MAX_ITEM_CHARS = 512
MAX_VALUE_CHARS = 2000
MAX_DEVICE_CHARS = 64
_CHANNELS = frozenset({"local", "lan"})


def judged_text_or_none(value: Any, limit: int) -> Optional[str]:
    """Bounded single-line true text; garbage/empty reads None.

    Delegates to ``profile_value.judge_single_line`` so control,
    bidi-format and lone-surrogate text is refused everywhere
    (surrogates crashed sqlite encoding; bidi reorders labels).
    """
    judged = judge_single_line(value, limit)
    return judged or None


def require_text(value: Any, limit: int, what: str) -> str:
    judged = judged_text_or_none(value, limit)
    if judged is None:
        raise ValueError(f"invalid {what}")
    return judged


def judged_channel(value: Any) -> str:
    return value if isinstance(value, str) and value in _CHANNELS else "local"


def judged_device_id(value: Any) -> str:
    return judged_text_or_none(value, MAX_DEVICE_CHARS) or ""


def masked_ipv4(value: Any) -> str:
    """Audit mask for a true IPv4 only; anything else reads empty."""
    if not isinstance(value, str):
        return ""
    try:
        addr = ipaddress.IPv4Address(value.strip())
    except ValueError:
        return ""
    parts = str(addr).split(".")
    return ".".join(parts[:3] + ["*"])


def judged_limit(value: Any, default: int, cap: int = 100) -> int:
    """True-int limit clamped [0, cap]; garbage reads the default."""
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return max(0, min(value, cap))


def judged_profile_value(value: Any) -> Any:
    """Bounded JSON-safe profile value: secret keys drop, strings and
    containers bounded, NaN/Inf/cycles/non-JSON read None.

    Strings are prompt-safe single lines (profile values are
    injected into the system prompt by ``summarize``): newline /
    control / bidi / surrogate chars cannot forge prompt lines
    or crash sqlite encoding, stock rows included.
    """
    if isinstance(value, str):
        return single_line_for_prompt(value, MAX_VALUE_CHARS)
    return judged_jsonable(
        value,
        redact=lambda s: single_line_for_prompt(s, MAX_VALUE_CHARS))


def render_profile_value(value: Any) -> str:
    """System-prompt rendering: judged scalar text or compact judged
    JSON, never a container repr (stock secret rows included)."""
    judged = judged_profile_value(value)
    if judged is None:
        return ""
    if isinstance(judged, str):
        return judged
    if isinstance(judged, bool):
        return "true" if judged else "false"
    if isinstance(judged, (int, float)):
        return str(judged) if math.isfinite(float(judged)) else ""
    try:
        return json.dumps(judged, ensure_ascii=False)[:MAX_VALUE_CHARS]
    except (TypeError, ValueError):
        return ""


def judged_epoch(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    number = float(value)
    return number if math.isfinite(number) and 0 <= number <= 4102444800 else 0.0


def loads_or_none(raw: Any) -> Any:
    """Stock JSON cell; bad/non-text reads the sentinel None pair."""
    if not isinstance(raw, str):
        return None, False
    try:
        return json.loads(raw), True
    except ValueError:
        return None, False
