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


# --- redis-check: RedisLease reply/stored shapes ---------------------------
# Lua replies and stored rows are backend-controlled text: int()
# coercion crashed on garbage, read True/"1" as a held lease, and
# secret/bidi holders and capabilities rode into LeaseView.

MAX_REDIS_COUNTER = 2 ** 63 - 1
MAX_REDIS_SCAN_KEYS = 100000


def redis_counter_or_none(value: Any, *, low: int = 0) -> Optional[int]:
    """Exact redis counter: int, or bounded decimal text/bytes.

    Lua returns the fencing token as text and INCR/epoch rows are
    stored decimal; bool/subclass/float/huge/negative never count.
    """
    if type(value) is int:
        return value if low <= value <= MAX_REDIS_COUNTER else None
    if type(value) is bytes:
        try:
            value = value.decode("ascii")
        except UnicodeDecodeError:
            return None
    if type(value) is not str or not value or len(value) > 19:
        return None
    digits = value[1:] if value.startswith("-") else value
    if not digits.isdigit() or (len(digits) > 1
                                and digits.startswith("0")):
        return None
    parsed = int(value)
    return parsed if low <= parsed <= MAX_REDIS_COUNTER else None


def redis_flag_or_none(value: Any) -> Optional[bool]:
    """Lua 0/1 reply as a real bool; garbage is None (fail closed)."""
    judged = redis_counter_or_none(value)
    if judged == 1 and type(value) is int:
        return True
    if judged == 0 and type(value) is int:
        return False
    return None


def redis_text_or_none(value: Any, max_len: int = 4096) -> Optional[str]:
    """Exact bounded redis text/bytes decoded, or None."""
    if type(value) is bytes:
        if len(value) > max_len:
            return None
        try:
            value = value.decode("utf-8")
        except UnicodeDecodeError:
            return None
    if type(value) is not str or len(value) > max_len:
        return None
    return value


def redis_acquire_result_or_none(value: Any):
    """Acquire Lua reply ``(flag, token, status)`` judged, or None.

    Returns ``(True, token)`` / ``(False, None)`` only for the exact
    shapes the script emits; a garbage status or token must never
    read as a held lease.
    """
    if type(value) not in (list, tuple) or len(value) != 3:
        return None
    flag = redis_flag_or_none(value[0])
    status = redis_text_or_none(value[2], 64)
    if flag is None or status is None:
        return None
    if flag:
        token = redis_counter_or_none(value[1], low=1)
        if token is None or status not in ("acquired", "renewed"):
            return None
        return (True, token)
    if status not in ("", "malformed", "era-changed"):
        return None
    return (False, None)


def redis_capabilities_or_none(value: Any) -> Optional[Tuple[str, ...]]:
    """Stored capabilities row: strict JSON list of judged names.

    A bare JSON string split per character, a dict yielded its
    keys, nested/secret entries rode verbatim, and 100k entries
    were materialised whole.
    """
    text = redis_text_or_none(value, 65536)
    if text is None:
        return None
    from src.common.atomic_value import strict_json_loads

    ok, parsed = strict_json_loads(text)
    if not ok or type(parsed) is not list:
        return None
    judged = capabilities_or_none(parsed)
    if judged is None:
        return None
    if any(redis_holder_or_none(cap) is None for cap in judged):
        return None
    return judged


def redis_holder_or_none(value: Any) -> Optional[str]:
    """Stored lease holder: judged identity, never secret/bidi."""
    import unicodedata

    from src.common.redaction import contains_secret

    judged = id_or_none(value)
    if judged is None or "|" in judged:
        return None
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs")
           for ch in judged):
        return None
    if contains_secret(judged):
        return None
    return judged
