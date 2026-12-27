"""Policy shape judgement sole authority (policy-check 20261226).

Policy surfaces read stored/caller shapes: a stored ``"false"`` must
never bool()-read as enabled, a bare string is one entry (never its
characters), dict keys are not claims, and non-string identities are
never str()-ified into repr principals. Judgement of *whether* a
policy allows something stays with each surface's existing authority
(TS cores, broker pipeline); this module only judges shapes.
"""
from __future__ import annotations

from typing import Any, Optional


def true_bool(value: Any) -> bool:
    """Only the real JSON/Python True is on."""
    return value is True


def strict_bool(value: Any, default: bool) -> Optional[bool]:
    """True/False pass, absent (None) takes default, garbage is None."""
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return None


def strict_int(value: Any) -> Optional[int]:
    """Real ints only; bool/float/str are garbage, not numbers."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def wire_int(value: Any) -> Optional[int]:
    """Int or decimal-digit string from a wire verdict; else None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if text and (text.isdigit()
                     or (text[0] == "-" and text[1:].isdigit())):
            return int(text)
    return None


def text_or_empty(value: Any) -> str:
    """Strings only; a list/dict identity reads empty, never repr."""
    return value if isinstance(value, str) else ""


def str_entries(value: Any) -> list:
    """A bare string is one entry; sequences keep string entries only.

    Dicts contribute nothing (keys are not entries/claims).
    """
    if isinstance(value, str):
        return [value]
    if isinstance(value, (list, tuple, set, frozenset)):
        return [item for item in value if isinstance(item, str)]
    return []


def claim_set(value: Any) -> set:
    """Lowercased claim names from a real sequence of strings only."""
    if isinstance(value, str) or not isinstance(
            value, (list, tuple, set, frozenset)):
        return set()
    return {item.strip().lower() for item in value
            if isinstance(item, str) and item.strip()}


def single_line_text(value: Any, cap: int) -> str:
    """Bounded single-line text for audit/log surfaces.

    Non-strings read empty (never repr); control characters --
    including newlines that would forge a second audit/log line --
    become spaces; result is capped.
    """
    if not isinstance(value, str):
        return ""
    cleaned = "".join(ch if ch.isprintable() else " " for ch in value)
    return cleaned.strip()[:cap]


def bounded_value_ok(value: Any, _depth: int = 0, _budget=None,
                     max_string: int = 4096) -> bool:
    """JSON-like condition/metadata value within sane bounds.

    A rule condition value or metadata blob is copied on every
    registration/evaluation; an unbounded list/string/nesting is a
    memory-amplification shape, not a policy.  Scalars pass;
    strings cap at 4096, containers at 1000 entries, depth at 6,
    and the whole tree at 4096 nodes.
    """
    if _budget is None:
        _budget = [4096]
    _budget[0] -= 1
    if _budget[0] < 0 or _depth > 6:
        return False
    if value is None or isinstance(value, bool):
        return True
    if isinstance(value, int):
        return abs(value) <= 10 ** 18
    if isinstance(value, float):
        return value == value and abs(value) != float("inf")
    if isinstance(value, str):
        return len(value) <= max_string
    if isinstance(value, (list, tuple, set, frozenset)):
        return len(value) <= 1000 and all(
            bounded_value_ok(v, _depth + 1, _budget, max_string)
            for v in value)
    if isinstance(value, dict):
        return len(value) <= 256 and all(
            isinstance(k, str) and len(k) <= 256
            and bounded_value_ok(v, _depth + 1, _budget, max_string)
            for k, v in value.items())
    return False


def finite_number(value: Any):
    """Finite real number (never bool/str/NaN/Inf), else None."""
    from .timestamp_value import judged_finite_number

    return judged_finite_number(value)


def canonical_rel_path(value: Any, *, allow_parent: bool = False):
    """Canonical repo-relative path, or None for garbage/escape shapes.

    ``.`` and empty segments collapse (``./src/security`` is
    ``src/security`` -- a dot segment must never bypass a blocked
    prefix), dotfiles keep their dot (``.env``/``.github`` are not
    ``env``/``github``), Windows trailing dot/space per segment is
    stripped (the OS strips it too), and colon/control segments
    (drive/ADS/NUL) are garbage.  ``..`` is garbage unless
    ``allow_parent`` (gate matching strips it and still matches).
    Case is preserved; compare with :func:`path_key`.
    """
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.replace("\\", "/").strip()
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    parts = []
    for seg in text.split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if not allow_parent:
                return None
            parts.append(seg)
            continue
        if ":" in seg:
            return None
        seg = seg.rstrip(". ")
        if not seg:
            return None
        parts.append(seg)
    return "/".join(parts) if parts else None


def path_key(rel: str) -> str:
    """Case-insensitive comparison key (Windows/macOS filesystems)."""
    return rel.lower()


def prefix_entries(value: Any) -> tuple:
    """Blocked-prefix list shape: a bare string is ONE prefix.

    Non-string/empty/garbage entries contribute nothing (never
    str()-ified into ``"None"``/``"123"`` prefixes); each entry is
    canonicalised so ``./src/security/`` blocks ``src/security``.
    """
    if isinstance(value, str):
        raw = [value]
    elif isinstance(value, (list, tuple, set, frozenset)):
        raw = list(value)
    else:
        return ()
    out = []
    for item in raw:
        canon = canonical_rel_path(item)
        if canon and canon not in out:
            out.append(canon)
    return tuple(out)


def mapping_or_empty(value: Any) -> dict:
    """Dict rows only; a stored string/list row reads empty."""
    return value if isinstance(value, dict) else {}


def scope_set(value: Any) -> set:
    """Held-scope shape: a bare string is ONE scope, sequences keep
    string entries only, dict keys are not scopes."""
    return {item.strip() for item in str_entries(value) if item.strip()}


def pending_seq_or_none(value: Any):
    """Audit seq for a pending id: a real non-negative int only.

    A dict/list seq must never repr into ``pending:{...}`` -- such a
    card could neither be approved nor rejected reliably.
    """
    seq = strict_int(value)
    if seq is None or seq < 0:
        return None
    return seq


# --- dual-engine retention policy contract shapes (policy-check-d) ---

def judged_policy_space(value: Any) -> Optional[str]:
    """Bounded single-token Space id only; garbage reads None.

    Retention callers travel under global_legacy: a container
    space must never repr (secret fields included) into the
    envelope bucket name."""
    from .failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_policy_method(value: Any, methods: Any) -> Optional[str]:
    from .failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_policy_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from .failure_value import failure_params_or_none
    return failure_params_or_none(value)


def policy_error_parts(error: Any) -> dict:
    """Judged error envelope parts; garbage reads neutral defaults."""
    from .failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "retention policy core refused"
    return parts


# --- budget/email policy adapter shapes (policy-check-e) ---

def judged_policy_int(value: Any, default: int = 0) -> int:
    """Wire int (int or digit string) bounded; garbage reads default.

    bool/float/container verdict fields must never int()-coerce
    (True -> 1 unpriced event, 1.9 -> 1 remaining)."""
    number = wire_int(value)
    if number is None or abs(number) > 10 ** 18:
        return default
    return number


def judged_policy_text(value: Any, cap: int = 256) -> str:
    """Single-line bounded identity text; containers read empty."""
    return single_line_text(value, cap)


def judged_policy_usd_text(value: Any) -> Optional[str]:
    """Finite real USD amount as decimal text; else None.

    A container/bool/NaN amount must never str()-repr into IPC."""
    number = finite_number(value)
    if number is None or isinstance(value, bool):
        return None
    return repr(float(number))


def judged_policy_ms(value: Any) -> Optional[int]:
    """Epoch-ms wire int within datetime range; else None."""
    number = wire_int(value)
    if number is None or not -62135596800000 <= number <= 253402300799999:
        return None
    return number


# --- gateway policy residual shapes (policy-check-f) ---

def judged_metadata(value: Any) -> dict:
    """Plain-dict token metadata only; evil subclasses read empty.

    A dict subclass ``get`` hook must never run on the auth path
    (it can crash the gate and leak its message); stored JWT
    metadata is a plain dict by construction."""
    return value if type(value) is dict else {}


def exact_text_or_none(value: Any, cap: int) -> Optional[str]:
    """Exact bounded text only; garbage/subclasses read None.

    A str subclass ``__str__``/``strip`` hook must never run on a
    policy gate (it can crash the gate and leak its message), and
    a container must never str()-repr into a channel/kind/sender
    field.  Callers pass plain text by construction."""
    if type(value) is not str or len(value) > cap:
        return None
    return value


def judged_epoch(value: Any) -> Optional[int]:
    """Account epoch: a real non-negative int only.

    ``True``/``1.9``/``"1"`` must never int()-coerce into a
    matching epoch (revocation precheck, policy-check-f)."""
    number = strict_int(value)
    if number is None or number < 0 or number > 10 ** 18:
        return None
    return number
