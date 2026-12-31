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
import unicodedata
from typing import Any, Optional

from .grant_value import grant_id_or_none
from .profile_value import judge_single_line, single_line_for_prompt
from src.common.policy_value import true_bool as _true_bool
paused_or_false = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

#: Counts beyond this are malformed by construction
#: for a single-owner desktop tray menu.
MAX_TRAY_COUNT = 10_000_000
#: Agent id / token bounds (ids are quoted into paths,
#: tokens into an Authorization header).
MAX_AGENT_ID = 256
MAX_TOKEN = 8192
#: State names become ``<state>.ico`` file segments.
_STATE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")




def count_or_none(value: Any) -> Optional[int]:
    """Canonical count: exact int in range, else unknown.

    Exact type (tray-check-b): an int subclass comparison
    hook crashed the snapshot / pause label instead of
    reading unknown.
    """
    if type(value) is not int:
        return None
    if not 0 <= value <= MAX_TRAY_COUNT:
        return None
    return value


def agent_id_or_none(value: Any) -> Optional[str]:
    """Agent id usable in a quoted path segment.

    Identity judgement delegates to the grant authority
    (tray-check-b): fullwidth / ``human:`` spellings fold
    to the one employee, namespace / ADS / encoded /
    Windows-device / secret / homoglyph spellings refuse
    -- before, each rode beside the bare id as a second
    employee, so pause/resume/announce counted and
    requested the same person repeatedly.  Edge-dot /
    double-dot / wildcard spellings refuse here too.
    """
    judged = grant_id_or_none(value)
    if not judged or len(judged) > MAX_AGENT_ID:
        return None
    if judged == "*" or judged.startswith(".") \
            or judged.endswith(".") or ".." in judged:
        return None
    return judged


def status_or_empty(value: Any) -> str:
    """Agent/goal status normalized for comparison.

    NFKC fold (tray-check-b): a fullwidth ``paused`` /
    ``failed`` / ``running`` read as none of them, so a
    paused employee was re-paused, a failed one read
    idle, and a running goal read idle.
    """
    judged = judge_single_line(value, 64)
    if not judged:
        return ""
    return unicodedata.normalize("NFKC", judged).casefold()


def token_or_empty(value: Any) -> str:
    """Bearer token: exact str, bounded, no whitespace/control.

    Exact type and C1 / NBSP / bidi / invisible refusal
    (tray-check-b): a str subclass ``strip()`` hook
    crashed token fetch, and C1/NBSP/bidi/ZWSP rode
    into the Authorization header beside the token.
    """
    if type(value) is not str or len(value) > MAX_TOKEN + 1024:
        return ""
    token = value.strip()
    if not token or len(token) > MAX_TOKEN:
        return ""
    if any(ord(char) <= 0x20 or ord(char) == 0x7F
           or unicodedata.category(char) in ("Cc", "Cf", "Zl", "Zp", "Zs")
           for char in token):
        return ""
    return token


def _exact_number(value: Any) -> Optional[float]:
    """Exact int/float as float, range-checked before convert.

    A giant int crashed ``float()`` with OverflowError
    (tray-check-b); subclass hooks never run.
    """
    if type(value) is int:
        if not -(10 ** 15) <= value <= 10 ** 15:
            return None
        return float(value)
    if type(value) is float:
        return value if math.isfinite(value) else None
    return None


def expires_or_zero(value: Any) -> float:
    """Token expiry epoch: finite non-negative, else 0."""
    expires = _exact_number(value)
    if expires is None or expires < 0:
        return 0.0
    return expires + 0.0  # normalize -0.0


#: Windows device stems are never a state file segment
#: (``CON.ico`` is the console device, tray-check-b).
_DEVICE_STEMS = {"con", "prn", "aux", "nul"} | {
    f"{prefix}{digit}" for prefix in ("com", "lpt")
    for digit in "123456789"}


def state_name_or_none(value: Any) -> Optional[str]:
    """Tray state name safe as one file-name segment."""
    if type(value) is not str or not _STATE_RE.match(value):
        return None
    if value.casefold() in _DEVICE_STEMS:
        return None
    return value


_ACTION_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


def action_name_or_empty(value: Any) -> str:
    """Menu action name, shadow spellings folded to the one action.

    Fullwidth / padded ``quit`` never matched the real
    action, so a disabled quit stayed clickable
    (tray-check-b).
    """
    judged = judge_single_line(value, 64)
    if not judged:
        return ""
    folded = unicodedata.normalize("NFKC", judged).casefold()
    return folded if _ACTION_RE.match(folded) else ""


def paused_payload_or_false(pairs: Any) -> bool:
    """Paused intent from judged JSON object pairs.

    Duplicate / shadow-spelled ``paused`` keys judge as
    that field and any real ``true`` wins
    (tray-check-b): appending ``"paused": false`` after
    a true, or spelling the key fullwidth, silently
    unpaused every employee on restart.
    """
    if type(pairs) is not list:
        return False
    for pair in pairs[:64]:
        if type(pair) is not tuple or len(pair) != 2:
            continue
        key, value = pair
        if type(key) is not str:
            continue
        folded = unicodedata.normalize(
            "NFKC", key.strip()).casefold()
        if folded == "paused" and value is True:
            return True
    return False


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
    """Finite duration clamped to [low, high], else default.

    duration-check 2026-12-28: garbage bounds/default rode
    out (NaN low + inf high read inf, inf default read inf);
    window/default judgement delegates duration_value.
    """
    from src.common.duration_value import (
        judged_duration_default, judged_duration_window)
    judged_low, judged_high = judged_duration_window(
        low, high, floor=0.0)
    duration = _exact_number(value)
    if duration is None:
        return judged_duration_default(
            default, judged_low, judged_high)
    return min(judged_high, max(judged_low, duration)) + 0.0


__all__ = [
    "MAX_TRAY_COUNT",
    "action_name_or_empty",
    "agent_id_or_none",
    "count_or_none",
    "duration_or_default",
    "expires_or_zero",
    "paused_or_false",
    "paused_payload_or_false",
    "state_name_or_none",
    "status_or_empty",
    "token_or_empty",
    "tray_text_for_display",
    "tray_text_or_empty",
]
