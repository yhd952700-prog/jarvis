"""Hotkey surface shape judgement sole authority
(hotkey-check 20261226).

Registrar verdict cleaning was automation-check; the remaining
hotkey faces were not: a bool/int env value enabled the global
hotkey, garbage combos crashed or repr-rode into errors, garbage
ctor values were stored (NaN timeout, negative poll, bool id,
non-callable trigger fake-registered), garbage peek messages
busy-spun a CPU, a WM_HOTKEY for another id fired the estop, a
different combo while registered fake-succeeded, and a
"false"-registered record read registered.  Write faces refuse;
read faces clean.  Flag/label judgement delegates to
``automation_value``/``action_value``.
"""
from __future__ import annotations

import math
from typing import Any, Dict, Optional, Tuple

from .automation_value import clean_label, verdict_flag
from .policy_value import int_in_range_or_default
from src.common.policy_value import TRUTHY_WORDS as _TRUE_VALUES

__all__ = [
    "clean_attempts", "combo_label", "combo_tokens", "env_flag",
    "hotkey_id_or_none", "message_hotkey_id", "timeout_or_none",
    "verdict_flag",
]

MAX_TOKENS = 6
MAX_TOKEN = 32
# Win32 RegisterHotKey application ids: 0x0000-0xBFFF.
MAX_HOTKEY_ID = 0xBFFF


def env_flag(env: Any, name: str) -> bool:
    """Only an explicit true string in a mapping enables."""
    if type(env) is not dict or type(name) is not str:
        return False
    value = env.get(name, "")
    return type(value) is str and value.strip().lower() in _TRUE_VALUES


def combo_tokens(value: Any) -> Optional[Tuple[str, ...]]:
    """Bounded text tokens or None; a bare string is not a combo."""
    if isinstance(value, (str, bytes)) or type(value) not in (list, tuple):
        return None
    if not 1 <= len(value) <= MAX_TOKENS:
        return None
    tokens = []
    for token in value:
        if not isinstance(token, str):
            return None
        token = token.strip().lower()
        if not token or len(token) > MAX_TOKEN:
            return None
        tokens.append(token)
    return tuple(tokens)


def combo_label(value: Any) -> Optional[str]:
    tokens = combo_tokens(value)
    return "+".join(tokens) if tokens else None


def hotkey_id_or_none(value: Any) -> Optional[int]:
    return int_in_range_or_default(value, 0, MAX_HOTKEY_ID, None)


def timeout_or_none(value: Any, low: float, high: float) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    number = float(value)
    if not math.isfinite(number) \
            or type(low) not in (int, float) \
            or type(high) not in (int, float) \
            or not math.isfinite(low) or not math.isfinite(high) \
            or not low <= number <= high:
        return None
    return number


def message_hotkey_id(message: Any, wm_hotkey: int) -> Optional[int]:
    """Hotkey id of a well-formed WM_HOTKEY message, else None."""
    if type(message) not in (list, tuple) or len(message) < 3:
        return None
    if message[1] != wm_hotkey or isinstance(message[1], bool):
        return None
    return hotkey_id_or_none(message[2])


def clean_attempts(value: Any) -> Tuple[Dict[str, object], ...]:
    if type(value) not in (list, tuple):
        return ()
    attempts = []
    for row in value[:16]:
        if type(row) is not dict:
            continue
        attempt: Dict[str, object] = {
            "combo": clean_label(row.get("combo"), 64),
            "ok": verdict_flag(row.get("ok")),
        }
        error = clean_label(row.get("error"), 200)
        if error:
            attempt["error"] = error
        attempts.append(attempt)
    return tuple(attempts)
