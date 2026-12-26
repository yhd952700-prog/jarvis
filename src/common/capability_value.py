"""Capability-grant shape judgement (capability check 2026-12-26).

Single authority for what may shape a capability grant across the
capability registry, sovereignty approval grants, and knowledge
export grants (``shell_value`` owns host-command grants;
``permission_value`` / ``identity_value`` own their faces -- this
module delegates token/list/text judgement to ``shell_value``).

Before this, each grant face read its own inputs loosely: a retired
capability still passed its scope check when named by exact
version, re-registering a capability silently widened its scope
and left stale owner/tag indexes, bare-string tags/actions were
split into characters, ``allow_wildcard="false"`` opened an
all-targets sovereignty grant, a hand-built grant object opened a
delegation window, list identities were stored as their repr, and
a stored export grant with a garbage scope read as
``knowledge_all`` at export time.  Write faces refuse (None /
caller raises); read faces clean garbage to empty/inactive and
never match a real grant.
"""
from __future__ import annotations

import math
from typing import Any, FrozenSet, List, Optional, Tuple

from .shell_value import (
    description_or_none, metadata_or_none, string_list_or_none,
    token_or_none)

MAX_TOKEN_CHARS = 256
MAX_TEXT_CHARS = 2000
MAX_ITEMS = 128
MAX_CAPABILITIES = 10000
MAX_GRANTS = 10000

__all__ = [
    "MAX_CAPABILITIES", "MAX_GRANTS", "actions_or_none",
    "days_or_none", "enum_value_or_none", "finite_epoch_or_none",
    "metadata_or_none", "single_line_or_none", "text_or_none",
    "token_or_none", "true_flag", "ttl_or_none",
]


def true_flag(value: Any) -> bool:
    """Only a real JSON True opens a grant / includes revoked rows."""
    return value is True


def single_line_or_none(value: Any,
                        max_chars: int = 512) -> Optional[str]:
    """Bounded single-line text (targets, document ids), or None."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > max_chars:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7f for ch in text):
        return None
    return text


def text_or_none(value: Any, max_chars: int = MAX_TEXT_CHARS,
                 *, allow_empty: bool = True) -> Optional[str]:
    """Bounded free text (name/description/reason/note), or None."""
    if value is None:
        return "" if allow_empty else None
    if not isinstance(value, str) or len(value) > max_chars \
            or "\x00" in value:
        return None
    if not allow_empty and not value.strip():
        return None
    return value


def enum_value_or_none(value: Any,
                       allowed: Tuple[str, ...]) -> Optional[str]:
    """Exact enum value (member or its string), or None.

    No case-folding: ``"l7"`` / ``"ACTIVE"`` are garbage, not a
    scope/status the caller may stumble into.
    """
    raw = getattr(value, "value", value)
    if isinstance(raw, str) and raw in allowed:
        return raw
    return None


def actions_or_none(value: Any) -> Optional[FrozenSet[str]]:
    """Granted action names: bare string is ONE action, garbage None."""
    if isinstance(value, (set, frozenset)):
        value = list(value)
    items = string_list_or_none(
        value, max_items=MAX_ITEMS, max_chars=MAX_TOKEN_CHARS)
    if items is None:
        return None
    if any(token_or_none(item, MAX_TOKEN_CHARS) is None for item in items):
        return None
    return frozenset(items)


def string_set_or_none(value: Any) -> Optional[FrozenSet[str]]:
    return actions_or_none(value)


def string_items_or_none(value: Any) -> Optional[List[str]]:
    items = actions_or_none(value)
    return sorted(items) if items is not None else None


def finite_epoch_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def ttl_or_none(value: Any, max_seconds: float) -> Optional[float]:
    """Grant TTL: finite number in (0, max]; bool/string refused."""
    number = finite_epoch_or_none(value)
    if number is None or number <= 0 or number > max_seconds:
        return None
    return number


def days_or_none(value: Any, max_days: int = 3650) -> Optional[int]:
    """Whole-day expiry: strict int in [1, max]; bool/float refused."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= max_days else None


# Re-exported judgement delegates (single authority stays shell_value).
description_text_or_none = description_or_none
