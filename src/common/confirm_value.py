"""Confirmation judgement (confirm-check 2026-12-27).

Sole authority for confirm ticket/switch shapes:
tampered expiry (text/inf/far-future) must never
consume, stored switch only a real bool may disable
confirmation, updated_by bounded single-line.
"""
from __future__ import annotations
from src.common.policy_value import CONCRETE_PATH_TYPE_NAMES

import math
import os
from typing import Any, Optional

MAX_UPDATED_BY = 128
MAX_SETTINGS_BYTES = 65536
_KNOWN_ENV = frozenset(
    {"off", "0", "false", "no", "disabled",
     "on", "1", "true", "yes", "enabled"})


def expiry_ok(created: Any, expires: Any, now: float,
              max_ttl: float) -> bool:
    """True only for finite numeric created/expires in window."""
    for value in (created, expires):
        if type(value) not in (int, float):
            return False
        if not math.isfinite(float(value)):
            return False
    if type(now) not in (int, float) or type(max_ttl) not in (int, float) \
            or not math.isfinite(float(now)) \
            or not math.isfinite(float(max_ttl)):
        return False
    return (float(created) <= now < float(expires)
            and float(expires) - float(created) <= max_ttl + 1.0)


def db_path_or_none(value: Any) -> Optional[str]:
    if (type(value).__module__ == "pathlib" and type(value).__name__ in CONCRETE_PATH_TYPE_NAMES):
        value = os.fspath(value)
    if type(value) is not str or not value.strip():
        return None
    if "\x00" in value:
        return None
    return value


def stored_switch_or_none(payload: Any) -> Optional[bool]:
    """Only a real JSON bool in the stored file counts."""
    if not type(payload) is dict:
        return None
    value = payload.get("confirmation_enabled")
    return value if isinstance(value, bool) else None


def updated_by_or_none(value: Any) -> Optional[str]:
    # Exact str first: evil __eq__/strip hooks crashed or
    # forged the updater identity (check-cluster-a6).
    if type(value) is not str:
        return None
    if (type(value) is str and value == ""):
        return ""
    text = value.strip()
    if not text or len(text) > MAX_UPDATED_BY:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    return text


def env_value_echo(raw: Any) -> str:
    """Echo only known switch spellings, never raw env."""
    if not isinstance(raw, str):
        return ""
    word = raw.strip().casefold()
    return word if word in _KNOWN_ENV else ""


__all__ = ["MAX_SETTINGS_BYTES", "db_path_or_none",
           "env_value_echo", "expiry_ok",
           "stored_switch_or_none", "updated_by_or_none"]
