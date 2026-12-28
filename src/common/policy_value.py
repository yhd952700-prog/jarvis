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

import unicodedata as _unicodedata

_MAX_ENTRIES = 1000
_MAX_TEXT = 4096


def _unsafe_text(text: str) -> bool:
    return any(_unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp")
               for ch in text)


def _secret_shaped(text: str) -> bool:
    from .session_value import secret_shaped_text
    return secret_shaped_text(text)


def _judged_cap(cap: Any, maximum: int = 1000000):
    if type(cap) is not int or not 1 <= cap <= maximum:
        return None
    return cap



def true_bool(value: Any) -> bool:
    """Only the real JSON/Python True is on."""
    return value is True


def strict_bool(value: Any, default: bool) -> Optional[bool]:
    """True/False pass, absent (None) takes default, garbage is None."""
    if value is None:
        return default if type(default) is bool else None
    if type(value) is bool:
        return value
    return None


def strict_int(value: Any) -> Optional[int]:
    """Real ints only; bool/float/str are garbage, not numbers."""
    if type(value) is not int:
        return None
    return value


def wire_int(value: Any) -> Optional[int]:
    """Int or ASCII decimal-digit string from a wire verdict; else None.

    Exact types only (a str subclass strip hook, a superscript or
    Arabic-Indic digit, or a 5000-digit string must never crash or
    impersonate a wire int); magnitude caps at 10**18."""
    if type(value) is int:
        return value if abs(value) <= 10 ** 18 else None
    if type(value) is str and len(value) <= 32:
        text = value.strip()
        digits = text[1:] if text.startswith("-") else text
        if digits and len(digits) <= 19 and digits.isascii() \
                and digits.isdigit():
            number = int(text)
            return number if abs(number) <= 10 ** 18 else None
    return None


def text_or_empty(value: Any) -> str:
    """Strings only; a list/dict identity reads empty, never repr."""
    if type(value) is not str or len(value) > _MAX_TEXT \
            or _unsafe_text(value) or _secret_shaped(value):
        return ""
    return value


def str_entries(value: Any) -> list:
    """A bare string is one entry; sequences keep string entries only.

    Exact containers/entries only (a list subclass ``__iter__`` must
    never fabricate entries), capped at 1000.  Secret-shaped entries
    are kept: scrub callers pass the very values to redact.  Dicts
    contribute nothing (keys are not entries/claims).
    """
    if type(value) is str:
        return [value] if len(value) <= 65536 else []
    if type(value) in (list, tuple, set, frozenset):
        return [item for item in list(value)[:_MAX_ENTRIES]
                if type(item) is str and len(item) <= 65536]
    return []


def claim_set(value: Any) -> set:
    """Lowercased claim names from a real sequence of strings only.

    Secret-shaped/unsafe entries are not claims and never ride."""
    if type(value) not in (list, tuple, set, frozenset):
        return set()
    return {item.strip().lower() for item in list(value)[:_MAX_ENTRIES]
            if type(item) is str and len(item) <= 256 and item.strip()
            and not _unsafe_text(item) and not _secret_shaped(item)}


def single_line_text(value: Any, cap: int) -> str:
    """Bounded single-line text for audit/log surfaces.

    Exact strings only; secret-shaped text reads empty (never rides
    an audit/log line); control characters -- including newlines
    that would forge a second audit/log line -- become spaces;
    work is bounded to a window around the cap, result capped.
    """
    judged = _judged_cap(cap)
    if type(value) is not str or judged is None:
        return ""
    window = value[:judged + 4096]
    if _secret_shaped(window):
        return ""
    cleaned = "".join(ch if ch.isprintable() else " " for ch in window)
    return cleaned.strip()[:judged]


def bounded_value_ok(value: Any, _depth: int = 0, _budget=None,
                     max_string: int = 4096) -> bool:
    """JSON-like condition/metadata value within sane bounds.

    Exact types only (evil container/dict hooks never run),
    secret-shaped keys/values never register; strings cap at
    max_string, containers at 1000 entries, depth at 6, and the
    whole tree at 4096 nodes.
    """
    cap = _judged_cap(max_string)
    if cap is None or type(_depth) is not int or _depth > 6:
        return False
    if _budget is None:
        _budget = [4096]
    if type(_budget) is not list or len(_budget) != 1 \
            or type(_budget[0]) is not int:
        return False
    _budget[0] -= 1
    if _budget[0] < 0:
        return False
    if value is None or type(value) is bool:
        return True
    if type(value) is int:
        return abs(value) <= 10 ** 18
    if type(value) is float:
        return value == value and abs(value) != float("inf")
    if type(value) is str:
        return len(value) <= cap and not _unsafe_text(value) \
            and not _secret_shaped(value)
    if type(value) in (list, tuple, set, frozenset):
        return len(value) <= 1000 and all(
            bounded_value_ok(v, _depth + 1, _budget, cap)
            for v in list(value))
    if type(value) is dict:
        return len(value) <= 256 and all(
            type(k) is str and len(k) <= 256 and not _unsafe_text(k)
            and not _secret_shaped(k)
            and bounded_value_ok(v, _depth + 1, _budget, cap)
            for k, v in value.items())
    return False


def finite_number(value: Any):
    """Finite real number (never bool/str/NaN/Inf), else None."""
    if type(value) not in (int, float):
        return None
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
    if type(value) is not str or len(value) > _MAX_TEXT \
            or not value.strip() or _unsafe_text(value) \
            or _secret_shaped(value):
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
    if type(rel) is not str or len(rel) > _MAX_TEXT:
        return ""
    return rel.lower()


def prefix_entries(value: Any) -> tuple:
    """Blocked-prefix list shape: a bare string is ONE prefix.

    Non-string/empty/garbage entries contribute nothing (never
    str()-ified into ``"None"``/``"123"`` prefixes); each entry is
    canonicalised so ``./src/security/`` blocks ``src/security``.
    """
    if type(value) is str:
        raw = [value]
    elif type(value) in (list, tuple, set, frozenset):
        raw = list(value)[:_MAX_ENTRIES]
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
    return value if type(value) is dict else {}


def scope_set(value: Any) -> set:
    """Held-scope shape: a bare string is ONE scope, sequences keep
    string entries only, dict keys are not scopes."""
    return {item.strip() for item in str_entries(value)
            if len(item) <= 256 and item.strip()
            and not _unsafe_text(item) and not _secret_shaped(item)}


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
    judged_default = default if type(default) is int \
        and abs(default) <= 10 ** 18 else 0
    number = wire_int(value)
    if number is None:
        return judged_default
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
    judged = _judged_cap(cap)
    if type(value) is not str or judged is None or len(value) > judged \
            or _unsafe_text(value) or _secret_shaped(value):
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
