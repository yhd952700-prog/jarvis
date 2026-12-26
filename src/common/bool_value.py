"""Boolean judgement: the single authority (bool-sweep 2026-12-26).

Stored/config/safety flags were coerced with ``bool(value)`` per
call site, so the string ``"false"`` (hand-edited JSON/YAML, a
DB text column, an env-style spelling) read as True: host
allowlist ``allow_shell``, pump gate ``allow``, plugin
``approved``, audit ``verified``, CORS ``allow_credentials``
and channel/skill/budget ``enabled`` all turned ON.  Env
switches spelled ``!= "0"`` had the same hole (``"false"``
enabled avatar persistence and workflow autostart).

All boolean normalization of untyped values goes through here.
Filter params keep their ``None``-default shape in
``filter_value.parse_bool_filter``, which delegates to the same
word tables.  Invalid/missing yields the caller's default, so
safety call sites fail closed by passing ``False`` (and
approval-required sites pass ``True`` when the key is present).
"""
from __future__ import annotations

import math
from typing import Any, Optional

TRUE_WORDS = frozenset({"1", "true", "yes", "on", "enable", "enabled"})
FALSE_WORDS = frozenset({"0", "false", "no", "off", "disable", "disabled"})


def parse_bool_or_none(value: Any) -> Optional[bool]:
    """Boolean value, or None when missing/invalid.

    Accepts real bools, int/float 0/1, and the usual string
    spellings (case/whitespace-insensitive).  Anything else --
    including NaN, other numbers, containers -- is invalid.
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        if value == 1:
            return True
        if value == 0:
            return False
        return None
    if isinstance(value, float):
        if math.isfinite(value) and value in (0.0, 1.0):
            return bool(value)
        return None
    if isinstance(value, str):
        word = value.strip().casefold()
        if word in TRUE_WORDS:
            return True
        if word in FALSE_WORDS:
            return False
    return None


def parse_bool(value: Any, default: bool = False) -> bool:
    """Boolean value, or ``default`` when missing/invalid."""
    parsed = parse_bool_or_none(value)
    return default if parsed is None else parsed


__all__ = ["TRUE_WORDS", "FALSE_WORDS", "parse_bool",
           "parse_bool_or_none"]
