"""Election residual shape judgement (election-check 20261226).

Election *decisions* stay with the coordination lease backends;
this module only judges shapes at the election layer, where backend
verdict garbage was trusted: acquire ``ok="false"`` crowned a
leader, garbage tokens crashed or coerced (``True`` -> token 1,
``1.5`` -> token 1), ``validate="false"`` kept leadership, a refused
release still reported a clean step-down, and stats reported a
stale leader / crashed on garbage rows. Identity judgement
delegates to ``lease_value``; duration judgement delegates to
``expiry_value`` -- no second identity/numeric authority.
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from src.common.expiry_value import epoch_or_none, positive_duration_ms_or_none
from src.common.lease_value import id_or_none, true_flag

#: Lease states a stats view may report; anything else reads None.
LEASE_STATES = ("held", "expired", "free", "released")
MAX_CANDIDATES = 1024
MAX_LISTENERS = 256
_LEASE_METHODS = ("acquire", "validate", "renew", "release")


def contestant_or_none(value: Any) -> Optional[str]:
    """Canonical contestant identity, or None (never a repr).

    Same shape the lease owner judgement accepts (bounded
    single-line, no encoding separator), whitespace-canonicalised
    so ``" node-1 "`` is the contestant the lease actually holds.
    """
    judged = id_or_none(value)
    if judged is None or "|" in judged:
        return None
    return judged


def token_int_or_none(value: Any) -> Optional[int]:
    """Fencing token as a real non-negative int, or None.

    ``FencingToken`` (an int subclass) and plain ints count;
    bool/float/string/container garbage never coerces into a token.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if not 0 <= value <= 2**63 - 1:
        return None
    return int(value)


def acquire_verdict_or_none(
        value: Any) -> Optional[Tuple[bool, Optional[int]]]:
    """``(ok, token_int)`` judged, or None for a garbage verdict.

    Only a real ``True`` with a judged token crowns a leader; only a
    real ``False`` with no token is a clean loss. ``ok="false"``,
    ``(True, "banana")`` and ``(False, token)`` are all garbage.
    """
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        return None
    ok, token = value
    if ok is True:
        judged = token_int_or_none(token)
        return (True, judged) if judged is not None else None
    if ok is False and token is None:
        return (False, None)
    return None


def lease_interface_or_none(value: Any) -> Any:
    """Injected lease with the four decision methods, else None."""
    if value is None:
        return None
    for name in _LEASE_METHODS:
        if not callable(getattr(value, name, None)):
            return None
    return value


def duration_ms_or_none(value: Any) -> Optional[float]:
    """Positive finite duration milliseconds, or None."""
    return positive_duration_ms_or_none(value)


def candidate_heartbeat_or_none(row: Any) -> Optional[float]:
    """Judged last-heartbeat epoch from a candidate row, or None."""
    if not isinstance(row, dict):
        return None
    return epoch_or_none(row.get("last_heartbeat"))


def view_holder_or_none(view: Any) -> Optional[str]:
    """Judged lease holder from a stats view, or None."""
    return contestant_or_none(getattr(view, "holder", None))


def view_state_or_none(view: Any) -> Optional[str]:
    """Judged lease state from a stats view, or None."""
    state = getattr(view, "state", None)
    return state if state in LEASE_STATES else None


def judged_candidates(
        candidates: Any) -> Dict[str, Dict[str, Any]]:
    """Candidate table with only judged identities/heartbeats."""
    if not isinstance(candidates, dict):
        return {}
    out: Dict[str, Dict[str, Any]] = {}
    for key, row in candidates.items():
        judged = contestant_or_none(key)
        heartbeat = candidate_heartbeat_or_none(row)
        if judged is None or heartbeat is None:
            continue
        out[judged] = {"last_heartbeat": heartbeat}
        if len(out) >= MAX_CANDIDATES:
            break
    return out


__all__ = [
    "LEASE_STATES",
    "MAX_CANDIDATES",
    "MAX_LISTENERS",
    "acquire_verdict_or_none",
    "candidate_heartbeat_or_none",
    "contestant_or_none",
    "duration_ms_or_none",
    "judged_candidates",
    "lease_interface_or_none",
    "token_int_or_none",
    "true_flag",
    "view_holder_or_none",
    "view_state_or_none",
]
