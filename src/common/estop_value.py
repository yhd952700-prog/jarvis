"""Emergency-stop surface shape judgement sole authority
(estop-check 20261226).

Registrar verdicts, hotkey combos, attempts and wait timeouts were
already judged (automation/hotkey-check); the remaining estop faces
were not: a HotkeyRegistration could read registered=True with no
valid combo, an unregister/modifier release returning False was
reported as released, garbage registrar/releaser values were stored
by the constructor and set_registrar, empty hotkeys reported
"all combinations unavailable", and concurrent register() calls
registered the hotkey multiple times.  Write faces refuse; read
faces clean.  Flag/label judgement delegates to
``automation_value``/``hotkey_value``.
"""
from __future__ import annotations

import re
from typing import Any, Optional

from .automation_value import verdict_flag
from .hotkey_value import combo_label

__all__ = [
    "combo_or_none", "registrar_ok", "release_ok", "releaser_ok",
    "verdict_flag",
]

_TOKEN = re.compile(r"^[a-z0-9_]{1,32}$")


def combo_or_none(value: Any) -> Optional[str]:
    """A registered combo label or None: bounded ``+``-joined key
    tokens only, never punctuation garbage or a container repr."""
    if not isinstance(value, str):
        return None
    label = combo_label(value.split("+"))
    if label is None:
        return None
    tokens = label.lower().split("+")
    if not all(_TOKEN.match(token) for token in tokens):
        return None
    return "+".join(tokens)


def registrar_ok(value: Any) -> bool:
    """A registrar is a callable or carries a callable register."""
    if value is None:
        return False
    if callable(getattr(value, "register", None)):
        return True
    return callable(value)


def releaser_ok(value: Any) -> bool:
    return callable(value)


def release_ok(value: Any) -> bool:
    """Release verdicts: None (legacy void) or true True released;
    False/"false"/garbage is a failed release, never fake success."""
    return value is None or value is True
