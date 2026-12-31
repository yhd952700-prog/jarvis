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

from src.common.expiry_value import (
    epoch_or_none,
    finite_number_or_none,
    positive_duration_ms_or_none,
)
from src.common.lease_value import id_or_none, true_flag
from src.common.policy_value import int_in_range_or_default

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
    """Fencing token as a real positive int, or None.

    ``FencingToken`` (an int subclass) and plain ints count;
    bool/float/string/container garbage never coerces into a token.
    Zero never counts: the first minted token is 1, so a zero
    verdict is backend garbage, not a crown (leader-check).
    """
    # Delegate to lease_value.fence_or_none: it alone knows the
    # canonical FencingToken (int subclass) shape and reads the
    # underlying int so subclass hooks cannot forge a token.
    # Exact-type-only here rejected every real backend token and
    # no leader could ever be crowned (ci-other-cluster-a29).
    from src.common.lease_value import fence_or_none
    judged = fence_or_none(value)
    if judged is None or judged < 1:
        return None
    return judged


def acquire_verdict_or_none(
        value: Any) -> Optional[Tuple[bool, Optional[int]]]:
    """``(ok, token_int)`` judged, or None for a garbage verdict.

    Only a real ``True`` with a judged token crowns a leader; only a
    real ``False`` with no token is a clean loss. ``ok="false"``,
    ``(True, "banana")`` and ``(False, token)`` are all garbage.
    """
    if type(value) not in (tuple, list) or len(value) != 2:
        return None
    ok, token = value
    if ok is True:
        judged = token_int_or_none(token)
        return (True, judged) if judged is not None else None
    if ok is False and token is None:
        return (False, None)
    return None


def lease_interface_or_none(value: Any) -> Any:
    """Injected lease with the four decision methods, else None.

    An exploding property reads as no interface: construction
    refuses neutrally instead of crashing with raw backend text
    (leader-check-b).
    """
    if value is None:
        return None
    for name in _LEASE_METHODS:
        try:
            method = getattr(value, name, None)
        except Exception:  # noqa: BLE001 - garbage lease reads None
            return None
        if not callable(method):
            return None
    return value


def stop_event_set(event: Any) -> bool:
    """Set a renewal stop event; tampered state never crashes."""
    try:
        setter = getattr(event, "set", None)
    except Exception:  # noqa: BLE001 - tampered event reads unset
        return False
    if not callable(setter):
        return False
    try:
        setter()
    except Exception:  # noqa: BLE001 - tampered event reads unset
        return False
    return True


def task_is_alive(task: Any) -> bool:
    """Renewal task liveness; tampered state reads not alive."""
    try:
        checker = getattr(task, "is_alive", None)
    except Exception:  # noqa: BLE001 - tampered task reads dead
        return False
    if not callable(checker):
        return False
    try:
        return checker() is True
    except Exception:  # noqa: BLE001 - tampered task reads dead
        return False


def duration_ms_or_none(value: Any) -> Optional[float]:
    """Positive finite duration milliseconds, or None."""
    return positive_duration_ms_or_none(value)


def candidate_heartbeat_or_none(row: Any) -> Optional[float]:
    """Judged last-heartbeat epoch from a candidate row, or None."""
    if type(row) is not dict:
        return None
    return epoch_or_none(row.get("last_heartbeat"))


def view_holder_or_none(view: Any) -> Optional[str]:
    """Judged lease holder from a stats view, or None.

    An exploding ``holder`` property reads None: the stats surface
    never crashes on a garbage view (leader-check).
    """
    try:
        holder = getattr(view, "holder", None)
    except Exception:  # noqa: BLE001 - garbage view reads None
        return None
    return contestant_or_none(holder)


def view_state_or_none(view: Any) -> Optional[str]:
    """Judged lease state from a stats view, or None.

    Only a real string in the known set counts; an object whose
    ``__eq__`` explodes never reaches the membership test.
    """
    try:
        state = getattr(view, "state", None)
    except Exception:  # noqa: BLE001 - garbage view reads None
        return None
    if not isinstance(state, str):
        return None
    return state if state in LEASE_STATES else None


#: Heartbeats are stamped by this process's clock; a heartbeat
#: further in the future than this is garbage, not activity.
MAX_HEARTBEAT_SKEW_SEC = 5.0


def error_label(exc: Any) -> str:
    """Backend/listener failure label: exception type name only.

    Exception text may carry secrets/paths and must never ride
    election logs; non-exception garbage reads a neutral label.
    """
    if isinstance(exc, BaseException):
        name = type(exc).__name__
        if name and len(name) <= 128 and name.isidentifier():
            return name
    return "ElectionError"


def generation_or_zero(value: Any) -> int:
    """Renewal generation counter; tampered garbage reads 0."""
    return int_in_range_or_default(value, 0, 2**63 - 1, 0)


def renewal_interval_sec(renewal_ms: Any, lease_ms: Any) -> float:
    """Seconds between renewals, always inside the lease TTL.

    A renewal_deadline at/after the lease duration would let the
    lease expire before the first renewal (leader flapping);
    the effective interval is capped at half the lease.
    """
    judged_renewal = duration_ms_or_none(renewal_ms)
    judged_lease = duration_ms_or_none(lease_ms)
    if judged_lease is None:
        return 0.05
    cap = max(0.05, judged_lease / 2000.0)
    if judged_renewal is None:
        return cap
    return min(max(0.05, judged_renewal / 1000.0), cap)


def judged_candidates(
        candidates: Any,
        now: Optional[float] = None) -> Dict[str, Dict[str, Any]]:
    """Candidate table with only judged identities/heartbeats.

    A future heartbeat (beyond clock skew) is dropped when ``now``
    is given: it would otherwise count active forever and never
    prune (leader-check).
    """
    if not isinstance(candidates, dict):
        return {}
    judged_now = finite_number_or_none(now) if now is not None else None
    out: Dict[str, Dict[str, Any]] = {}
    for key, row in dict.items(candidates):
        judged = contestant_or_none(key)
        heartbeat = candidate_heartbeat_or_none(row)
        if judged is None or heartbeat is None:
            continue
        if judged_now is not None \
                and heartbeat > judged_now + MAX_HEARTBEAT_SKEW_SEC:
            continue
        out[judged] = {"last_heartbeat": heartbeat}
        if len(out) >= MAX_CANDIDATES:
            break
    return out


__all__ = [
    "LEASE_STATES",
    "MAX_CANDIDATES",
    "MAX_HEARTBEAT_SKEW_SEC",
    "MAX_LISTENERS",
    "acquire_verdict_or_none",
    "candidate_heartbeat_or_none",
    "contestant_or_none",
    "duration_ms_or_none",
    "error_label",
    "generation_or_zero",
    "judged_candidates",
    "lease_interface_or_none",
    "renewal_interval_sec",
    "stop_event_set",
    "task_is_alive",
    "token_int_or_none",
    "true_flag",
    "view_holder_or_none",
    "view_state_or_none",
]
