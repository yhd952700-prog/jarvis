"""Invite shape judgement (invite check 2026-12-26).

Single authority for the owner-invites-member activation-code
shapes stored on account nodes.  a2a invite-link tokens stay with
``src.common.token_value`` (token-check-c); this module only
judges activation hash / expiry / attempt-count shapes so stored
garbage can neither crash verification, grant extra attempts,
nor ride a repr into the account record.

Stored faces clean garbage fail-closed: a malformed hash reads
empty (no live code), a malformed expiry reads None (expired),
and a malformed attempt count reads as exhausted.
"""
from __future__ import annotations

import re
from typing import Any, Optional

from src.common.iso_time import parse_iso_datetime

_HASH_RE = re.compile(r"sha256:[0-9a-f]{64}")


def activation_hash_or_empty(value: Any) -> str:
    """Only a real ``sha256:<64 hex>`` digest is a live code hash."""
    if isinstance(value, str) and _HASH_RE.fullmatch(value):
        return value
    return ""


def activation_expires_or_none(value: Any) -> Optional[str]:
    """Only a parseable ISO timestamp proves a code is fresh."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parse_iso_datetime(value)
    except ValueError:
        return None
    return value


def activation_attempts_or_none(value: Any, cap: int) -> Optional[int]:
    """True int within ``0..cap`` only; bool/float/str/negative is garbage."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 0 or value > cap:
        return None
    return value


def activation_attempts_stored(value: Any, cap: int) -> int:
    """Stored attempt count: garbage reads exhausted, never extra tries."""
    judged = activation_attempts_or_none(value, cap)
    return cap if judged is None else judged
