"""Single-use action permit judgement sole authority.

Learned from PansaLegrand/open-source-skydive (Apache-2.0, audit
2026-12-29): each desktop change needs a fresh target and one
single-use permit; the driver rechecks cancellation at the last
moment, a stale observation or changed target cancels the pending
action, and an unclear readback pauses for inspection instead of
retrying (retrying a toggle could reverse the first press).

This module only judges permit records and the last-moment facts;
issuing, consuming and executing stay with their callers. Garbage
never may run: unknown shapes read None / False, never a default
permit.
"""
from __future__ import annotations

import math
from typing import Any, Optional

MAX_ID_CHARS = 200
MAX_ACTION_CHARS = 100


def _exact_text(value: Any, cap: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > cap:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    return text


def _exact_epoch(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    number = float(value)
    if not math.isfinite(number):
        return None
    return number


def permit_record_or_none(value: Any) -> Optional[dict]:
    """Judged permit record or None.

    Exact fields only: permit/action/target/observation identity,
    issued<expires epochs, and a real consumed flag. A string
    "false" consumed flag is garbage, never an unused permit.
    """
    if not isinstance(value, dict):
        return None
    permit_id = _exact_text(value.get("permit_id"), MAX_ID_CHARS)
    action = _exact_text(value.get("action"), MAX_ACTION_CHARS)
    target_id = _exact_text(value.get("target_id"), MAX_ID_CHARS)
    observation_id = _exact_text(
        value.get("observation_id"), MAX_ID_CHARS)
    issued_at = _exact_epoch(value.get("issued_at"))
    expires_at = _exact_epoch(value.get("expires_at"))
    consumed = value.get("consumed")
    if permit_id is None or action is None or target_id is None \
            or observation_id is None or issued_at is None \
            or expires_at is None or expires_at <= issued_at \
            or type(consumed) is not bool:
        return None
    return {
        "permit_id": permit_id,
        "action": action,
        "target_id": target_id,
        "observation_id": observation_id,
        "issued_at": issued_at,
        "expires_at": expires_at,
        "consumed": consumed,
    }


def permit_may_run(permit: Any, *, now: Any, cancelled: Any,
                   observation_id: Any, target_id: Any,
                   consumed: Any = None) -> bool:
    """Last-moment recheck: may this permit run right now?

    Refuses when cancelled (only a real False is not cancelled),
    when the current observation or target differs from the one
    the permit was issued against, when already consumed, and
    outside the issued..expires window (expiry instant included
    in refusal). ``consumed`` overrides the record flag when the
    caller holds fresher consumption state; garbage there refuses.
    """
    record = permit_record_or_none(permit)
    if record is None or cancelled is not False:
        return False
    moment = _exact_epoch(now)
    if moment is None or not record["issued_at"] <= moment \
            < record["expires_at"]:
        return False
    if _exact_text(observation_id, MAX_ID_CHARS) \
            != record["observation_id"]:
        return False
    if _exact_text(target_id, MAX_ID_CHARS) != record["target_id"]:
        return False
    used = record["consumed"] if consumed is None else consumed
    return used is False


def settle_verdict(readback_verified: Any) -> str:
    """Settle a performed action from its readback.

    Only a real True verifies. False, unknown and garbage pause
    for inspection; nothing here authorizes a retry.
    """
    return "verified" if readback_verified is True else "pause"
