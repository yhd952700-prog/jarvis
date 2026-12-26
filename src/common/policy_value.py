"""Policy shape judgement sole authority (policy-check 20261226).

Policy surfaces read stored/caller shapes: a stored ``"false"`` must
never bool()-read as enabled, a bare string is one entry (never its
characters), dict keys are not claims, and non-string identities are
never str()-ified into repr principals. Judgement of *whether* a
policy allows something stays with each surface's existing authority
(TS cores, broker pipeline); this module only judges shapes.
"""
from __future__ import annotations

from typing import Any, Optional


def true_bool(value: Any) -> bool:
    """Only the real JSON/Python True is on."""
    return value is True


def strict_bool(value: Any, default: bool) -> Optional[bool]:
    """True/False pass, absent (None) takes default, garbage is None."""
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return None


def strict_int(value: Any) -> Optional[int]:
    """Real ints only; bool/float/str are garbage, not numbers."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def wire_int(value: Any) -> Optional[int]:
    """Int or decimal-digit string from a wire verdict; else None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if text and (text.isdigit()
                     or (text[0] == "-" and text[1:].isdigit())):
            return int(text)
    return None


def text_or_empty(value: Any) -> str:
    """Strings only; a list/dict identity reads empty, never repr."""
    return value if isinstance(value, str) else ""


def str_entries(value: Any) -> list:
    """A bare string is one entry; sequences keep string entries only.

    Dicts contribute nothing (keys are not entries/claims).
    """
    if isinstance(value, str):
        return [value]
    if isinstance(value, (list, tuple, set, frozenset)):
        return [item for item in value if isinstance(item, str)]
    return []


def claim_set(value: Any) -> set:
    """Lowercased claim names from a real sequence of strings only."""
    if isinstance(value, str) or not isinstance(
            value, (list, tuple, set, frozenset)):
        return set()
    return {item.strip().lower() for item in value
            if isinstance(item, str) and item.strip()}
