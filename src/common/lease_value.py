"""Lease residual shape judgement (lease-check 20261226).

Lease *decisions* stay with their authorities -- the TS computer
lease core, the distributed coordination backends. This module only
judges shapes at the persistence/calling boundaries: a ``"false"``
desktop switch read as enabled, container ids stored as their repr
(Space isolation by repr), bare-string capabilities split into
characters, garbage era/TTL coerced into a held lease, and garbage
TS verdicts persisted before the reader crashed on them. Finite/TTL
judgement delegates to ``expiry_value``; single-line/text judgement
delegates to ``capability_value`` -- no second numeric/text authority.
"""
from __future__ import annotations

from typing import Any, List, Optional, Tuple

from src.common.capability_value import single_line_or_none, text_or_none
from src.common.expiry_value import epoch_or_none, positive_ttl_or_none

MAX_ID_CHARS = 256
MAX_PATH_CHARS = 4096
MAX_CAPABILITIES = 128


def id_or_none(value: Any) -> Optional[str]:
    """Bounded single-line identity, or None (never a repr)."""
    return single_line_or_none(value, MAX_ID_CHARS)


def optional_text_or_none(value: Any) -> Optional[str]:
    """Optional bounded path/label text; None/empty reads empty."""
    if value is None or value == "":
        return ""
    return text_or_none(value, MAX_PATH_CHARS)


def true_flag(value: Any) -> bool:
    """Only a real True opens a switch / grants a takeover."""
    return value is True


def stored_switch_on(value: Any) -> bool:
    """Stored switch fact: only integer 1 (or True) is ON.

    A stored ``"false"`` text / 2 / NaN is garbage and reads OFF --
    the local-desktop gate must never open on a truthy string.
    """
    return value is True or (type(value) is int and value == 1)


def ttl_seconds_or_none(value: Any) -> Optional[float]:
    """Positive finite lease TTL seconds, or None (refuse)."""
    return positive_ttl_or_none(value)


def epoch_seconds_or_none(value: Any) -> Optional[float]:
    """Finite renderable epoch seconds, or None."""
    return epoch_or_none(value)


def fence_or_none(value: Any) -> Optional[int]:
    """Non-negative fencing counter (real int only), or None."""
    if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 2**63 - 1:
        return value
    return None


def era_or_none(value: Any) -> Optional[int]:
    """Optional era: None stays None, else a real non-negative int.

    Returns ``-1`` sentinel for garbage so callers can tell
    "no era" from "malformed era" (which must refuse, not store).
    """
    if value is None:
        return None
    judged = fence_or_none(value)
    return judged if judged is not None else -1


def capabilities_or_none(value: Any) -> Optional[Tuple[str, ...]]:
    """Granted capabilities: bare string is ONE, garbage is None."""
    if value is None:
        return ()
    if isinstance(value, str):
        one = id_or_none(value)
        return (one,) if one else None
    if not isinstance(value, (list, tuple, set, frozenset)):
        return None
    if len(value) > MAX_CAPABILITIES:
        return None
    out: List[str] = []
    for item in value:
        judged = id_or_none(item)
        if judged is None:
            return None
        if judged not in out:
            out.append(judged)
    return tuple(out)


def id_list_or_none(value: Any) -> Optional[List[str]]:
    """Verdict id list: only a real list/tuple of identities."""
    if not isinstance(value, (list, tuple)) or len(value) > 1024:
        return None
    out: List[str] = []
    for item in value:
        judged = id_or_none(item)
        if judged is None:
            return None
        out.append(judged)
    return out


def heartbeat_interval_seconds(value: Any, default: float = 300.0) -> float:
    """Renewal interval clamped [0.01, 600]; garbage reads default.

    A NaN interval made ``Event.wait(nan)`` return immediately, so the
    renewer busy-looped heartbeats; a container/string interval
    crashed the thread. Only a finite real number is honoured.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    number = float(value)
    if number != number or number in (float("inf"), float("-inf")) \
            or number <= 0:
        return default
    return min(max(number, 0.01), 600.0)


def expiry_ms_or_none(value: Any) -> Optional[int]:
    """TS verdict expiry: real non-negative int ms, or None.

    ``int("123")``/``int(True)``/``int(1.9)`` coerced garbage verdicts
    into a held lease expiry; NaN crashed the caller.
    """
    if isinstance(value, int) and not isinstance(value, bool) \
            and 0 <= value <= 2**63 - 1:
        return value
    return None


def mapping_list_or_none(value: Any) -> Optional[List[dict]]:
    """Lease snapshot list: only a real list/tuple of mappings."""
    if not isinstance(value, (list, tuple)) or len(value) > 4096:
        return None
    out: List[dict] = []
    for item in value:
        if not isinstance(item, dict):
            return None
        out.append(dict(item))
    return out


def bool_or_none(value: Any) -> Optional[bool]:
    """Real bool only; ``"false"``/1/container garbage reads None.

    A truthy ``"false"`` recovery flag invented a healthy save, and
    ``bool("false")`` read an abandoned-claim verdict as abandoned --
    the claim-steal direction. Garbage must refuse, not coerce.
    """
    return value if isinstance(value, bool) else None


def epoch_ms_or_none(value: Any) -> Optional[int]:
    """Epoch seconds (real finite number) -> int ms, or None.

    String/container/bool/NaN/inf/huge times crashed the abandoned
    claim check or multiplied into garbage; judged via the epoch
    authority and bounded non-negative.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    judged = epoch_seconds_or_none(value)
    if judged is None or judged < 0:
        return None
    return int(round(judged * 1000))


def decision_or_none(value: Any) -> Optional[str]:
    """Bounded single-line verdict decision/action, or None."""
    return id_or_none(value)


def endpoint_list_or_none(value: Any) -> Optional[List[str]]:
    """Backend endpoints: real list/tuple of bounded labels.

    A bare string split per character (``"localhost:2379"`` became
    14 one-char endpoints); container entries repr-rode into keys.
    """
    if not isinstance(value, (list, tuple)) or not value \
            or len(value) > 64:
        return None
    out: List[str] = []
    for item in value:
        judged = id_or_none(item)
        if judged is None:
            return None
        out.append(judged)
    return out


def connect_timeout_or_none(value: Any) -> Optional[float]:
    """Positive finite connect timeout seconds, or None."""
    return positive_ttl_or_none(value)
