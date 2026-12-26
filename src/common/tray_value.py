"""Tray boundary judgement (tray check 2026-12-26).

Single authority for the desktop tray's canonical
shapes: the paused-intent flag, employee/approval
counts shown on the menu, agent id/status rows, the
local-session token, tray state names used as file
name segments, and tray text (tooltip / menu label /
balloon) plus poll/notify durations.

The tray only ever writes canonical shapes itself
(real bool flag, integer counts from its own API,
five known states plus safe custom names), so this
authority refuses non-canonical values instead of
converting them: a stored ``{"paused": "false"}``
read as paused, ``employee_count: inf`` crashed the
snapshot, ``count: true`` read as one pending
approval, a list token was str()-ified into the
Authorization header, and a state name containing
``../`` walked out of the icon directory.  Generic
untyped conversion stays with bool_value/count_value/
duration_value; the tray poll (every 4s) does not
pay an IPC round trip to re-judge its own canonical
API shapes, it only checks them.
"""
from __future__ import annotations

import math
import re
from typing import Any, Optional

from .profile_value import judge_single_line, single_line_for_prompt

#: Counts beyond this are malformed by construction
#: for a single-owner desktop tray menu.
MAX_TRAY_COUNT = 10_000_000
#: Agent id / token bounds (ids are quoted into paths,
#: tokens into an Authorization header).
MAX_AGENT_ID = 256
MAX_TOKEN = 8192
#: State names become ``<state>.ico`` file segments.
_STATE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


def paused_or_false(value: Any) -> bool:
    """Paused intent: only a real JSON ``true`` pauses."""
    return value is True


def count_or_none(value: Any) -> Optional[int]:
    """Canonical count: real int in range, else unknown."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if not 0 <= value <= MAX_TRAY_COUNT:
        return None
    return value


def agent_id_or_none(value: Any) -> Optional[str]:
    """Agent id usable in a quoted path segment."""
    judged = judge_single_line(value, MAX_AGENT_ID)
    if not judged:
        return None
    if "/" in judged or "\\" in judged:
        return None
    return judged


def status_or_empty(value: Any) -> str:
    """Agent status normalized for comparison."""
    judged = judge_single_line(value, 64)
    return judged.casefold() if judged else ""


def token_or_empty(value: Any) -> str:
    """Bearer token: bounded, no whitespace/control."""
    if not isinstance(value, str):
        return ""
    token = value.strip()
    if not token or len(token) > MAX_TOKEN:
        return ""
    if any(ord(char) <= 0x20 or ord(char) == 0x7F for char in token):
        return ""
    return token


def expires_or_zero(value: Any) -> float:
    """Token expiry epoch: finite non-negative, else 0."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    expires = float(value)
    return expires if math.isfinite(expires) and expires >= 0 else 0.0


def state_name_or_none(value: Any) -> Optional[str]:
    """Tray state name safe as one file-name segment."""
    if not isinstance(value, str):
        return None
    return value if _STATE_RE.match(value) else None


def tray_text_or_empty(value: Any, max_chars: int) -> str:
    """Tooltip/menu/balloon text: one bounded line."""
    judged = judge_single_line(value, max_chars)
    return judged if judged is not None else ""


def tray_text_for_display(value: Any, max_chars: int) -> str:
    """Legacy/internal text -> one safe bounded line."""
    return single_line_for_prompt(value, max_chars)


def duration_or_default(
    value: Any, default: float, *, low: float, high: float
) -> float:
    """Finite duration clamped to [low, high], else default."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    duration = float(value)
    if not math.isfinite(duration):
        return default
    return min(high, max(low, duration))


__all__ = [
    "MAX_TRAY_COUNT",
    "agent_id_or_none",
    "count_or_none",
    "duration_or_default",
    "expires_or_zero",
    "paused_or_false",
    "state_name_or_none",
    "status_or_empty",
    "token_or_empty",
    "tray_text_for_display",
    "tray_text_or_empty",
]
