"""Automation surface shape judgement sole authority
(automation-check 20261226).

Contracts/sessions were already judged (action/session-check);
the remaining automation faces were not: a TS verdict or space
checker returning "false" was bool()-read as an open gate, a
hotkey registrar returning "false" fake-registered, confirmation
tickets issued for bool/float steps and repr session identities,
garbage consume crashed instead of refusing, and garbage audit
rows crashed replay.  Write faces refuse; read faces clean.
Label/step/flag judgement delegates to ``action_value``.
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from .action_value import (
    MAX_REF, action_label_or_none, clean_summary, clean_text,
    finite_time_or_none, flag_or_false, step_or_none, text_or_none,
)
from .policy_value import strict_int

__all__ = [
    "clean_count_or_zero", "clean_hotkeys", "clean_label",
    "clean_params", "clean_replay_text", "clean_timestamp",
    "flag_or_false", "identity_or_none", "kind_or_unknown",
    "preview_or_none", "step_or_none", "verdict_flag",
]


def identity_or_none(value: Any) -> Optional[str]:
    """Non-empty bounded single-line identity or None."""
    label = action_label_or_none(value, MAX_REF)
    return label or None


def preview_or_none(value: Any, high: int = 200) -> Optional[str]:
    text = text_or_none(value, 2000)
    return None if text is None else text[:high]


def kind_or_unknown(value: Any) -> str:
    if not isinstance(value, str):
        return "unknown"
    return value.strip().lower() or "unknown"


def verdict_flag(value: Any) -> bool:
    """Gate/checker verdicts: only true True opens."""
    return flag_or_false(value)


def clean_hotkeys(value: Any) -> Tuple[Tuple[str, ...], ...]:
    """Hotkey combos: a bare string is not a combo list, garbage
    keys drop the combo, never repr a key into a registration."""
    if isinstance(value, (str, bytes)) or not isinstance(
            value, (list, tuple)):
        return ()
    combos = []
    for combo in value[:16]:
        if isinstance(combo, (str, bytes)) or not isinstance(
                combo, (list, tuple)) or not 1 <= len(combo) <= 6:
            continue
        keys = [action_label_or_none(key, 32) for key in combo]
        if all(keys):
            combos.append(tuple(key.lower() for key in keys if key))
    return tuple(combos)


def clean_label(value: Any, high: int = MAX_REF) -> str:
    return clean_text(value, high)


def clean_replay_text(value: Any) -> str:
    return clean_text(value, MAX_REF)


def clean_params(value: Any) -> Dict[str, Any]:
    return clean_summary(value)


def clean_timestamp(value: Any) -> float:
    number = finite_time_or_none(value)
    return number if number is not None and number >= 0 else 0.0


def clean_count_or_zero(value: Any) -> int:
    number = strict_int(value)
    return number if number is not None and number >= 0 else 0
