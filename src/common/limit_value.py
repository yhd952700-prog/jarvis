"""Upper-limit boundary validation (limit-sweep 2026-12-26).

Single authority for caps whose whole job is to bound something:
delegation depth, task counts, session/goal hot sets, in-flight
requests, concurrent executors, cache entries. A cap supplied as
inf/NaN/bool/huge used to crash ``int()`` or silently become
"unlimited" -- the exact failure the cap exists to prevent.
Finite values clamp into ``[low, high]``; invalid values land on
the shipped default, never on unlimited. Reuses the size
authority's finite-number judgement; this module only names the
limit semantics so call sites read as caps, not byte sizes.
"""
from __future__ import annotations
from src.common.policy_value import NULL_WORDS

import math
from typing import Any, Optional

from .size_value import bounded_size, clamped_size
from .policy_value import int_in_range_or_default


def clamped_limit(value: Any, *, default: int, low: int = 1,
                  high: int = 10000) -> int:
    """Finite cap clamped to [low, high]; invalid -> default."""
    return clamped_size(value, default=default, low=low, high=high)


def bounded_limit(value: Any, *, low: int = 1,
                  high: int = 10000) -> Optional[int]:
    """Cap if finite and within [low, high], else None."""
    return bounded_size(value, low=low, high=high)


#: Monthly token soft-limit ceiling (employee budget tokens
#: limit uses the same 1e12 bound in ai/budget).
MAX_TOKEN_LIMIT = 1_000_000_000_000


def token_limit_or_none(value: Any) -> Optional[int]:
    """Strict token limit: integral, finite, within bound.

    ``bounded_limit`` truncates 1.5 to 1 (size semantics);
    a token limit silently rewritten to a different limit
    is the failure being prevented, so non-integral floats
    and float strings are rejected before delegating the
    range judgement to the size authority. Bool is never
    a limit. Invalid -> None; callers fail closed.
    """
    if type(value) is bool or value is None:
        return None
    if type(value) is float and (
            not math.isfinite(value) or not value.is_integer()):
        return None
    if type(value) is str:
        text = value.strip()
        # cap-check-c: a 5000-digit string crashed int() and an
        # evil int subclass ran hooks downstream; exact types
        # and a bounded scan only.
        # limit-check-e: superscript digit crashed int() and
        # fullwidth/Arabic digits, sign and leading-zero
        # spellings were second spellings of one limit; only
        # canonical ASCII digits judge.
        if len(text) > 32 or not text.isascii() \
                or not text.isdigit() \
                or (len(text) > 1 and text.startswith("0")):
            return None
        value = int(text)
    elif type(value) not in (int, float):
        return None
    return bounded_limit(value, low=0, high=MAX_TOKEN_LIMIT)


def _shadow_identity(text: str) -> bool:
    """Encoded/PUA/leading-mark/colon-shadow second identity.

    Percent-encoded spellings (``alice%3aads``), private-use /
    unassigned glyphs, a leading combining mark and ADS/edge/
    double colons rode rate keys and quota owners beside the
    bare identity (limit-check-e); judgement delegates to the
    grant authority, bare ``%`` prose keeps.
    """
    import re
    import unicodedata

    from .grant_value import _colon_shadow, _shadow_glyph

    if re.search(r"%[0-9A-Fa-f]{2}", text):
        return True
    if _shadow_glyph(text) or _colon_shadow(text):
        return True
    return bool(text) and unicodedata.category(
        text[0]).startswith("M")


def judged_quota_owner(value: Any) -> Optional[str]:
    """Quota owner identity: bounded real text, else None.

    A container owner used to partially write a quota, then crash
    unhashable in the owner index, leaving the secret-bearing row
    behind. Identity judgement delegates to the open-text authority.
    """
    from .usage_value import usage_label_or_none

    # limit-check-d: fullwidth/NBSP spellings were a second
    # quota owner beside the canonical one; homoglyph/filler/
    # reserved/split-secret owners rode in.  Canonical label
    # authority judges identity (exact str, one spelling).
    text = usage_label_or_none(value, 256)
    if not text:
        return None
    # quota-check-c: namespace prefixes (agent:/space:/human/)
    # and Windows alias/path spellings (CON/alice./a/b) were a
    # second quota bucket beside the bare owner while approval/
    # budget/consent already refused them; reserved placeholders
    # rode too.  Reserved judgement delegates to the approval
    # authority, component judgement to the path authority;
    # "system" (the default owner) and café/Chinese keep.
    from .approval_value import _reserved_identity
    from .path_value import component_or_none

    if _reserved_identity(text) or component_or_none(text) is None \
            or _shadow_identity(text):
        return None
    return text


def judged_quota_metadata(value: Any) -> dict:
    """Quota/allocation metadata: judged copy, secret keys dropped."""
    if not isinstance(value, dict):
        return {}
    # quota-check-c: shadow duplicate keys (Name+name, fullwidth
    # twins) rode as two fields in quota metadata; one spelling
    # per key or the whole metadata reads empty.
    from .principal_names import shadow_fold_text

    seen = set()
    for key in value:
        if type(key) is not str:
            return {}
        folded = shadow_fold_text(key)
        if folded in seen:
            return {}
        seen.add(folded)
    from .log_value import judged_jsonable, prune_judged_none

    cleaned = judged_jsonable(value)
    if not isinstance(cleaned, dict):
        return {}
    # quota-check-d: separator-split secret values and
    # sensitive synonym keys (csrf/jwt) rode quota metadata
    # past the exact-secret redaction; sensitive-key judgement
    # delegates to the auth authority, split-secret/shadow
    # judgement to the grant authority.  "author" keeps.
    from .auth_value import _sensitive_key
    from .grant_value import _shadow_glyph, _split_secret

    def _clean(item):
        if type(item) is dict:
            return {
                key: _clean(val) for key, val in item.items()
                if type(key) is str and not _sensitive_key(key)
                and not (type(val) is str and (
                    _split_secret(val) or _shadow_glyph(val)))}
        if type(item) is list:
            return [_clean(val) for val in item
                    if not (type(val) is str and (
                        _split_secret(val) or _shadow_glyph(val)))]
        return item

    # ci-cluster-shard21: split-secret values were nulled
    # by judged_jsonable before _clean could drop their
    # keys (quota-check-d {"note": None}).
    return prune_judged_none(value, _clean(cleaned))


def judged_quota_purpose(value: Any) -> str:
    """Allocation purpose: bounded real text, else empty."""
    if type(value) is not str or len(value) > 8192:
        return ""
    import unicodedata

    from .audit_value import _unsafe
    from .grant_value import _shadow_glyph
    from .grant_value import _split_secret

    text = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFKC", value))
    text = " ".join(text.split())
    # limit-check-d: separator-split secrets and invisible
    # fillers rode into allocation purpose; evil str hooks
    # forged it.  Exact str, unsafe/split-secret reads empty.
    # limit-check-e: separator-split secrets (s.k-/s@k-/ghp/.)
    # and PUA/leading-mark text rode purpose past the audit
    # split scan; grant authority judges split secrets.
    if not text or len(text) > 500 or any(
            _unsafe(ch) for ch in text) or _split_secret(text) \
            or _shadow_glyph(text) \
            or unicodedata.category(text[0]).startswith("M"):
        return ""
    if not any(ch.isalnum() for ch in text):
        return ""
    return text


#: Rate-limit shell bounds (limit-check-b): a cap above this is
#: effectively unlimited, the failure the cap exists to prevent.
MAX_RATE_LIMIT = 1_000_000
MAX_RATE_WINDOW = 30 * 86400


def judged_rate_limit(value: Any) -> Optional[int]:
    """Rate limit: true int within bound, else None (fail closed)."""
    return int_in_range_or_default(value, 1, MAX_RATE_LIMIT, None)


def judged_rate_window(value: Any) -> Optional[int]:
    """Rate window seconds: true int within bound, else None."""
    return int_in_range_or_default(value, 1, MAX_RATE_WINDOW, None)


def judged_rate_key(value: Any) -> Optional[str]:
    """Rate-limit key/identity: bounded real text, else None.

    A container identifier used to ride its repr (secret included)
    into the bucket key and result; a 100k-char key was stored
    whole. Identity judgement delegates to the open-text authority.
    """
    from .usage_value import usage_label_or_none

    # limit-check-d: a fullwidth key was a second rate-limit
    # bucket beside the canonical one (limit bypass by
    # spelling); homoglyph/filler/pure-punctuation/wildcard
    # and split-secret keys rode in.  Canonical label
    # authority judges identity (exact str, one spelling).
    text = usage_label_or_none(value, 512)
    if not text:
        return None
    # limit-check-e: encoded/PUA/ADS/edge-colon spellings and
    # reserved placeholders were second buckets beside the
    # canonical key; separator-split secrets (s@k-/ghp/.) rode
    # in.  Composite scope keys (user:alice:api), endpoints
    # (/api/v1) and model scopes (llama3:8b) keep.
    from .grant_value import _split_secret

    if text.casefold() in NULL_WORDS \
            or _shadow_identity(text) or _split_secret(text):
        return None
    return text


def judged_header_int(value: Any) -> int:
    """Header integer from a possibly tampered result: finite
    non-negative int, else 0 (inf/NaN/container never crash)."""
    if type(value) not in (int, float):
        return 0
    try:
        number = float(value)
    except OverflowError:
        return 0
    if not math.isfinite(number) or number < 0:
        return 0
    return min(int(number), MAX_RATE_LIMIT * 1000)


#: Cost quota ceiling (budget authority MAX_BUDGET_COST
#: precedent): an env/config cost quota of 1e308 is an
#: unlimited quota wearing a number (quota-check-b).
MAX_QUOTA_COST = 1e9


def judged_quota_cost(value: Any) -> Optional[float]:
    """Cost quota: finite within [0, MAX_QUOTA_COST], else None."""
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None  # quota-check-c: giant int crashed float()
    if not math.isfinite(number) or not 0 <= number <= MAX_QUOTA_COST:
        return None
    return number + 0.0  # -0.0 -> 0.0


#: Per-type quota limit ceilings (quota-check-d): a limit of
#: 1e308 for any resource type is an unlimited quota wearing
#: a number -- the failure the quota exists to prevent.
#: Generous above shipped defaults (CPU 16, memory 32GiB,
#: storage 500GiB, token 1e6, time 3600s, cost env-capped).
MAX_QUOTA_LIMITS = {
    "cpu": 1_000_000.0,
    "memory": float(2**63 - 1),
    "storage": float(2**63 - 1),
    "token": float(MAX_TOKEN_LIMIT),
    "time": float(3660 * 86400),
    "cost": MAX_QUOTA_COST,
}


def judged_quota_limit(value: Any, kind: Any) -> Optional[float]:
    """Quota limit for a resource kind: finite within its
    ceiling, else None (fail closed).  Exact numeric only;
    string conversion stays with the money authority at the
    call site.  -0.0 normalizes to 0.0."""
    if type(kind) is not str or kind not in MAX_QUOTA_LIMITS:
        return None
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    if not math.isfinite(number) \
            or not 0 <= number <= MAX_QUOTA_LIMITS[kind]:
        return None
    return number + 0.0


def judged_allocation_id(value: Any) -> Optional[str]:
    """Allocation id: exact bounded id text, else None.

    An evil str subclass ran __hash__/__eq__ hooks inside
    the allocation dict lookup (quota-check-b); padded /
    invisible spellings were second ids.  Exact str of id
    characters only, one spelling.
    """
    if type(value) is not str or not 1 <= len(value) <= 256:
        return None
    if not all(ch.isascii() and (ch.isalnum() or ch in "._-")
               for ch in value):
        return None
    # quota-check-c: reserved placeholders (null/undefined/
    # global_legacy), Windows device names and pure-punctuation
    # ids rode as allocation ids beside real ones.
    from .approval_value import _reserved_identity
    from .path_value import _windows_alias_stem

    if not any(ch.isalnum() for ch in value) \
            or _reserved_identity(value) \
            or _windows_alias_stem(value):
        return None
    # limit-check-e: edge punctuation (.alice/alice./-alice)
    # and double dots were second allocation ids beside the
    # bare one (trailing dot is the same file on Windows).
    if not (value[0].isalnum() and value[-1].isalnum()) \
            or ".." in value:
        return None
    # quota-check-d: a secret-shaped id (sk-...) passed the
    # id-character judgement and echoed in usage snapshots;
    # secret shape delegates to the session authority.
    from .session_value import secret_shaped_text

    if secret_shaped_text(value):
        return None
    return value


def judged_quota_expiry(value: Any, now: Any) -> Optional[Any]:
    """Allocation expiry: future exact datetime or None.

    Returns the normalized naive-UTC expiry, ``False`` for
    an invalid/past/absurd expiry, ``None`` for no expiry.
    An already-expired allocation used to reserve and then
    commit as if live (quota-check-b).
    """
    if value is None:
        return None
    from datetime import datetime, timedelta, timezone

    if type(value) is not datetime or type(now) is not datetime:
        return False
    # quota-check-c: an aware ``now`` crashed the naive/aware
    # comparison; normalize both sides to naive UTC.  Only
    # exact timezone/ZoneInfo tzinfo -- a tzinfo subclass ran
    # hooks inside astimezone.
    from zoneinfo import ZoneInfo

    def _naive_utc(moment):
        if moment.tzinfo is None:
            return moment
        if type(moment.tzinfo) not in (timezone, ZoneInfo):
            return None
        try:
            return moment.astimezone(timezone.utc).replace(
                tzinfo=None)
        except OverflowError:
            return None  # extreme stamp, UTC out of range (a26)

    expiry = _naive_utc(value)
    moment = _naive_utc(now)
    if expiry is None or moment is None:
        return False
    if not moment < expiry <= moment + timedelta(days=3660):
        return False
    return expiry
