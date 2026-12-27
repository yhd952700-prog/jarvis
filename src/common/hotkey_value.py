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
from typing import Any, Dict, Mapping, Optional, Tuple

from .automation_value import clean_label, verdict_flag

__all__ = [
    "clean_attempts", "combo_label", "combo_tokens", "env_flag",
    "hotkey_id_or_none", "message_hotkey_id", "timeout_or_none",
    "verdict_flag",
]

_TRUE_VALUES = {"1", "true", "yes", "on"}
MAX_TOKENS = 6
MAX_TOKEN = 32
# Win32 RegisterHotKey application ids: 0x0000-0xBFFF.
MAX_HOTKEY_ID = 0xBFFF


def env_flag(env: Any, name: str) -> bool:
    """Only an explicit true string in a mapping enables."""
    if not isinstance(env, Mapping):
        return False
    value = env.get(name, "")
    return isinstance(value, str) and value.strip().lower() in _TRUE_VALUES


def combo_tokens(value: Any) -> Optional[Tuple[str, ...]]:
    """Bounded text tokens or None; a bare string is not a combo."""
    if isinstance(value, (str, bytes)) or not isinstance(value, (list, tuple)):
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
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= MAX_HOTKEY_ID else None


def timeout_or_none(value: Any, low: float, high: float) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or not low <= number <= high:
        return None
    return number


def message_hotkey_id(message: Any, wm_hotkey: int) -> Optional[int]:
    """Hotkey id of a well-formed WM_HOTKEY message, else None."""
    if not isinstance(message, (list, tuple)) or len(message) < 3:
        return None
    if message[1] != wm_hotkey or isinstance(message[1], bool):
        return None
    return hotkey_id_or_none(message[2])


def clean_attempts(value: Any) -> Tuple[Dict[str, object], ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    attempts = []
    for row in value[:16]:
        if not isinstance(row, Mapping):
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
