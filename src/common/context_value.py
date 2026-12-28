"""Residual context shape judgement sole authority (context-check 2026-12-27).

Judges the remaining context faces only: request-origin context
(``request_context``; origin-check covered HTTP Origin, not this) and
personal-profile context (``personal_context``). Before this, a
container IP crashed ``mask_ip`` while ``999.999.999.999``/``a.b.c.d``
masked as if real, an unknown channel plus a container device id
(secret included) rode into audit details, a garbage origin object
crashed ``origin_details``, container principal/key crashed profile
writes with ProgrammingError, secret-dict and 100k-char values rode
``summarize`` into the system prompt, garbage limits crashed or
sliced backwards, an empty suggest query matched everything, and one
bad-JSON stock row crashed the whole profile. Nested-value cleaning
delegates to ``log_value.judged_jsonable``.

Profile-check-b 2026-12-27: string values kept newlines/bidi
verbatim into ``summarize`` (the system-prompt text, so a fact
value could forge a fake system line), lone surrogates crashed
sqlite encoding, and judged text accepted bidi/surrogates.
Single-line judgement delegates to ``profile_value`` (sole
authority); profile values are prompt-safe single lines.

Context-check-c 2026-12-27: evil subclass hooks crashed the
channel/IP/limit/epoch faces, secret-shaped device/principal/
key/value text rode audit and the system prompt, giant ints
crashed epoch conversion, stock JSON duplicate keys/NaN
revived, superscript digits crashed verdict parsing, and
huge padded text was strip-scanned unbounded. Exact copies,
raw-length-first, secret-shape refusal (delegated to
``session_value``) and strict stock JSON close the residue.

Context-check-d 2026-12-27: ``human:``/NFD principal
spellings split one owner into shadow profiles, ``role:``
stored, CGJ/VS shadow ids passed, normalised-duplicate
keys second-won, cookie/session/otp/bearer nested keys
rode, and far-future timestamps rendered as real.
"""
from __future__ import annotations

import ipaddress
import json
import math
import re
import time
import unicodedata
from typing import Any, Optional

from .log_value import judged_jsonable
from .profile_value import judge_single_line, single_line_for_prompt
from .session_value import secret_shaped_text

MAX_PRINCIPAL_CHARS = 256
MAX_KEY_CHARS = 256
MAX_ITEM_CHARS = 512
MAX_VALUE_CHARS = 2000
MAX_DEVICE_CHARS = 64
_CHANNELS = frozenset({"local", "lan"})


def _invisible_identity(text: str) -> bool:
    # CGJ / variation selectors (Mn) split one visual identity
    # into shadow spellings (context-check-d).
    return any(
        ch == "\u034f" or "\ufe00" <= ch <= "\ufe0f"
        or "\U000e0100" <= ch <= "\U000e01ef"
        or unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp")
        and ch not in ("\u200c", "\u200d")
        for ch in text)


def _reserved_identity(text: str) -> bool:
    folded = text.casefold()
    return (folded.startswith(("role:", "principal:"))
            or text == "__unassigned__")


def judged_text_or_none(value: Any, limit: int) -> Optional[str]:
    """Bounded single-line true text; garbage/empty reads None.

    Delegates to ``profile_value.judge_single_line`` so control,
    bidi-format and lone-surrogate text is refused everywhere
    (surrogates crashed sqlite encoding; bidi reorders labels).
    """
    if type(limit) is not int or not 1 <= limit <= 100_000:
        return None
    if not isinstance(value, str):
        return None
    # Raw length first: huge padding was strip-scanned
    # unbounded before the cap applied (c).
    text = str.__str__(value)
    if type(text) is not str or len(text) > limit + 1024:
        return None
    judged = judge_single_line(text, limit)
    if not judged or secret_shaped_text(judged):
        return None
    # NFC fold: NFD/NFC spellings of one key/name are one
    # identity, not two shadow rows (context-check-d).
    return unicodedata.normalize("NFC", judged)


def require_text(value: Any, limit: int, what: str) -> str:
    judged = judged_text_or_none(value, limit)
    if judged is None:
        raise ValueError(f"invalid {what}")
    return judged


def judged_principal_id(value: Any) -> str:
    """Canonical principal for context stores; garbage reads "".

    Delegates folding to ``principal_names`` (sole authority):
    ``human:alice``/``alice`` and NFD/NFC are one principal,
    reserved ``role:``/``principal:``/``__unassigned__`` and
    secret/invisible spellings never store (context-check-d:
    personal context split one owner into shadow profiles and
    stored ``role:admin``). Cap stays the context 256.
    """
    if not isinstance(value, str):
        return ""
    text = str.__str__(value)
    if type(text) is not str or len(text) > 4096:
        return ""
    from .principal_names import normalize_principal
    canonical = normalize_principal(text)
    if not canonical or len(canonical) > MAX_PRINCIPAL_CHARS:
        return ""
    if _invisible_identity(canonical) or _reserved_identity(canonical):
        return ""
    if secret_shaped_text(canonical):
        return ""
    return canonical


def require_principal_id(value: Any) -> str:
    judged = judged_principal_id(value)
    if not judged:
        raise ValueError("invalid principal")
    return judged


def judged_channel(value: Any) -> str:
    # Exact copy first: evil hash/eq hooks crashed the set
    # membership test (c).
    if not isinstance(value, str):
        return "local"
    text = str.__str__(value)
    return text if type(text) is str and text in _CHANNELS else "local"


def judged_device_id(value: Any) -> str:
    return judged_text_or_none(value, MAX_DEVICE_CHARS) or ""


def masked_ipv4(value: Any) -> str:
    """Audit mask for a true IPv4 only; anything else reads empty."""
    if not isinstance(value, str):
        return ""
    text = str.__str__(value)
    if type(text) is not str or len(text) > 64:
        return ""
    try:
        addr = ipaddress.IPv4Address(text.strip())
    except ValueError:
        return ""
    parts = str(addr).split(".")
    return ".".join(parts[:3] + ["*"])


def judged_limit(value: Any, default: int, cap: int = 100) -> int:
    """True-int limit clamped [0, cap]; garbage reads the default.

    Exact int values only (subclass comparison hooks never
    run); garbage default/cap read bounded defaults (c)."""
    fallback = int.__int__(default) if isinstance(default, int) \
        and not isinstance(default, bool) else 0
    fallback = max(0, min(fallback, 1_000_000))
    if isinstance(cap, bool) or not isinstance(cap, int):
        return fallback
    cap = max(0, min(int.__int__(cap), 1_000_000))
    fallback = min(fallback, cap)
    if isinstance(value, bool) or not isinstance(value, int):
        return fallback
    return max(0, min(int.__int__(value), cap))


_PROFILE_SENSITIVE_SEGMENTS = frozenset(
    {"cookie", "session", "otp", "bearer", "passwd"})


def _profile_sensitive_key(key: str) -> bool:
    segments = [seg.lower() for seg in re.split(
        r"[^A-Za-z0-9]+|(?<=[a-z0-9])(?=[A-Z])", key) if seg]
    return any(seg in _PROFILE_SENSITIVE_SEGMENTS for seg in segments)


def _profile_pre_clean(value: Any, depth: int = 0) -> Any:
    """Exact-container pre-clean: normalised-duplicate keys
    first-wins and cookie/session/otp/bearer variants drop
    before ``judged_jsonable`` (which kept ``cookie`` and let
    ``"a "``/``"a"`` second-wins; context-check-d). Evil/other
    shapes pass through for the log authority to judge."""
    if depth > 8:
        return value
    if type(value) is dict:
        out = {}
        for key, item in list(dict.items(value))[:1000]:
            if type(key) is str:
                canonical = unicodedata.normalize(
                    "NFC", str.__str__(key).strip())
                if not canonical or canonical in out:
                    continue
                if _profile_sensitive_key(canonical):
                    continue
                out[canonical] = _profile_pre_clean(item, depth + 1)
            else:
                out[key] = _profile_pre_clean(item, depth + 1)
        return out
    if type(value) in (list, tuple):
        return [_profile_pre_clean(item, depth + 1)
                for item in value[:1000]]
    return value


def judged_profile_value(value: Any) -> Any:
    """Bounded JSON-safe profile value: secret keys drop, strings and
    containers bounded, NaN/Inf/cycles/non-JSON read None.

    Strings are prompt-safe single lines (profile values are
    injected into the system prompt by ``summarize``): newline /
    control / bidi / surrogate chars cannot forge prompt lines
    or crash sqlite encoding, stock rows included.
    """
    if isinstance(value, str):
        # Exact copy + pre-slice: evil iteration hooks and
        # megabyte values were cleaned whole before the cap;
        # secret-shaped values never ride storage/prompt (c).
        text = str.__str__(value)
        if type(text) is not str:
            return ""
        text = text[:MAX_VALUE_CHARS * 4]
        if secret_shaped_text(text):
            return ""
        return single_line_for_prompt(text, MAX_VALUE_CHARS)
    return judged_jsonable(
        _profile_pre_clean(value),
        redact=lambda s: "" if secret_shaped_text(s)
        else single_line_for_prompt(s, MAX_VALUE_CHARS))


def render_profile_value(value: Any) -> str:
    """System-prompt rendering: judged scalar text or compact judged
    JSON, never a container repr (stock secret rows included)."""
    judged = judged_profile_value(value)
    if judged is None:
        return ""
    if isinstance(judged, str):
        return judged
    if isinstance(judged, bool):
        return "true" if judged else "false"
    if isinstance(judged, int):
        number = int.__int__(judged)
        return str(number) if abs(number) <= 10 ** 18 else ""
    if isinstance(judged, float):
        number = float.__float__(judged)
        return repr(number) if math.isfinite(number) else ""
    try:
        return json.dumps(judged, ensure_ascii=False)[:MAX_VALUE_CHARS]
    except (TypeError, ValueError):
        return ""


def judged_epoch(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    # Exact numeric value first: giant ints crashed float()
    # and evil float hooks threw their secret (c).
    # Past + 300s skew only: a far-future updated_at rode
    # rendering as a real timestamp (context-check-d).
    ceiling = min(4102444800.0, time.time() + 300)
    if isinstance(value, int):
        number = int.__int__(value)
        return float(number) if 0 <= number <= ceiling else 0.0
    number = float.__float__(value)
    return number if math.isfinite(number) and 0 <= number <= ceiling else 0.0


MAX_STOCK_JSON_CHARS = 1_000_000


def loads_or_none(raw: Any) -> Any:
    """Stock JSON cell; bad/non-text reads the sentinel None pair.

    Strict parse (duplicate keys/NaN refused, delegated to
    ``atomic_value``) and bounded: a tampered duplicate-key
    cell revived the later value, NaN rode rendering (c)."""
    if not isinstance(raw, str):
        return None, False
    text = str.__str__(raw)
    if type(text) is not str or len(text) > MAX_STOCK_JSON_CHARS:
        return None, False
    from .atomic_value import strict_json_loads
    ok, parsed = strict_json_loads(text)
    return (parsed, True) if ok else (None, False)


# --- context-check-b 2026-12-27: compression/budget residual ---
# classify/estimate ran evil str-subclass hooks (secret out);
# engine-result evil property crashed compress (promised never
# raise); audit ids rode 100k; original store followed symlinks
# outside, duplicate keys revived expired entries, unbounded
# put/get; budget verdict backfill unjudged (bogus env source
# returned (None, "env"), index -1 wrapped to another message,
# garbage window echoed in ValueError).

MAX_ID_CHARS = 256
MAX_ORIGINAL_CHARS = 1_000_000
MAX_ORIGINAL_FILE_BYTES = 4 * 1024 * 1024


def exact_text(value: Any, limit: Optional[int] = None) -> Optional[str]:
    """Exact copy of true text; subclass hooks never run."""
    if not isinstance(value, str):
        return None
    text = str.__str__(value)
    if type(text) is not str:
        return None
    if limit is not None and (type(limit) is not int or limit < 0
                              or len(text) > limit):
        return None
    return text


def bounded_id(value: Any, limit: int = MAX_ID_CHARS) -> str:
    if type(limit) is not int or not 1 <= limit <= 4096:
        return ""
    text = exact_text(value, limit + 64)
    if text is None:
        return ""
    # Normalized identity: padded variants split one Space/
    # principal into two; secret/unsafe ids rode audit (c).
    text = unicodedata.normalize("NFC", text.strip())
    if not text or len(text) > limit or secret_shaped_text(text):
        return ""
    if _invisible_identity(text) or _reserved_identity(text):
        return ""
    return text


def verdict_int(value: Any, low: int, high: int) -> Optional[int]:
    """TS verdict integer: exact int or bounded digit text."""
    if type(low) is not int or type(high) is not int or low > high:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        number = int.__int__(value)
    elif isinstance(value, str):
        text = exact_text(value, 20)
        # ASCII digits only: superscript isdigit() crashed
        # int(), Arabic-Indic digits silently parsed (c).
        digits = text[1:] if text and text.startswith("-") else text
        if not digits or not all("0" <= ch <= "9" for ch in digits):
            return None
        number = int(text)
    else:
        return None
    return number if low <= number <= high else None


def verdict_indices(value: Any, count: int) -> Optional[list]:
    """Verdict index list: exact ints in range, no wrap/dupes."""
    if type(count) is not int or not 0 <= count <= 10_000_000:
        return None
    if type(value) is not list or len(value) > count:
        return None
    out = []
    seen = set()
    for item in value:
        index = verdict_int(item, 0, max(count - 1, 0)) \
            if count else None
        if index is None or index in seen:
            return None
        seen.add(index)
        out.append(index)
    return out


def original_entry_times_ok(data: Any, now: Optional[float] = None) -> bool:
    """Stored-original time consistency (context-check-d).

    A tampered far-future ``created_at``/``expires_at`` made
    an original immortal and eviction-proof. True entries:
    created in the past (+300s skew), expiry after creation
    and within the 30-day TTL ceiling.
    """
    if type(data) is not dict:
        return False
    moment = time.time() if now is None else now
    created = data.get("created_at")
    expires = data.get("expires_at")
    for value in (created, expires):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        if not math.isfinite(float(value)):
            return False
    return (0 <= float(created) <= moment + 300
            and float(created) < float(expires)
            <= float(created) + 30 * 24 * 3600)


def strict_json_object(raw: Any) -> Optional[dict]:
    """Stored original entry: strict JSON object, duplicate keys
    and NaN refused (delegates atomic_value sole authority)."""
    text = exact_text(raw, MAX_ORIGINAL_FILE_BYTES)
    if text is None:
        return None
    from .atomic_value import strict_json_loads
    ok, parsed = strict_json_loads(text)
    return parsed if ok and type(parsed) is dict else None
