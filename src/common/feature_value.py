"""Feature-flag shape judgement sole authority (feature-check).

The flag verdicts live in the TS core
(``sidecar/src/feature-flags-judgement.ts``); this module judges
only the Python-side shapes the adapter probes and stores. Before
this, a bare-string allowlist/spaces widened to single characters
(subject "a" was allowlisted by "alice", Space "s" was in scope
of "s1"), tampered bare-string sets substring-matched, evil str
``__eq__``/``__hash__`` impersonated subject/Space/key, secret /
bidi / huge keys and secret allowlist entries were stored and
matched, ``approval_required="false"`` read True and tampered
approval values rode out raw, container key/subject crashed
lookups, a garbage Space read as present context, a surrogate
subject crashed bucket hashing, and unbounded allowlists stored
whole. Every judgement here is exact-type, bounded, and
secret/bidi/control-free, fail-closed: write shapes raise, read
shapes judge to missing/undefined, and a garbage stored Space
scope never widens to every Space.
"""
from __future__ import annotations

from src.common.principal_names import RESERVED_SPACE_PREFIXES

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import LINE_PARAGRAPH_SEPARATOR_CATEGORIES
from src.common.policy_value import NONSPACING_ENCLOSING_MARK_CATEGORIES

import unicodedata
from typing import Any, Optional

from src.common.redaction import contains_secret

MAX_IDENTITY = 500
MAX_RAW_IDENTITY = 100000
MAX_ITEMS = 10000


def identity(value: Any) -> str:
    """Judged flag key / Space / subject text, or ''.

    Exact str, stripped canonical form, bounded, no
    secret/bidi/control/surrogate text.
    """
    # feature-check-b: raw-length cap mis-killed padded legit
    # names; scan is bounded, canonical length still capped.
    if type(value) is not str or len(value) > MAX_RAW_IDENTITY:
        return ""
    # flag-check-b: shadow identities -- NFD/NFC and NBSP
    # spellings were two keys/subjects/Spaces, CGJ/VS/tag/
    # noncharacter/Zl/Zp and pure-combining names stored,
    # space-split secrets rode.  Canonical NFC + Zs fold;
    # ZWNJ/ZWJ legit names retained.
    if any(unicodedata.category(ch) in LINE_PARAGRAPH_SEPARATOR_CATEGORIES
           for ch in value):
        return ""
    cleaned = unicodedata.normalize("NFC", value)
    cleaned = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in cleaned)
    cleaned = " ".join(cleaned.split())
    if not cleaned or len(cleaned) > MAX_IDENTITY:
        return ""
    for ch in cleaned:
        if ch in JOINER_CHARS:
            continue
        if unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES \
                or ch == "\u034f" \
                or "\ufe00" <= ch <= "\ufe0f" \
                or "\U000e0100" <= ch <= "\U000e01ef" \
                or "\ufdd0" <= ch <= "\ufdef" \
                or ch in ("\ufffe", "\uffff"):
            return ""
    # feature-check-b: pure punctuation is not a name (letter,
    # number, or pictograph substance required); reserved
    # envelope/principal spellings never impersonate; a
    # combining-mark-split secret is scanned de-marked.
    if not any(unicodedata.category(ch)[0] in "LN"
               or unicodedata.category(ch) == "So"
               for ch in cleaned):
        return ""
    squashed = cleaned.replace(" ", "").lower()
    # Reserved judgement delegates to the catalog leet
    # authority: exact-only here let glob@l_legacy /
    # gl0bal-legacy / __un@ssigned__ pose beside the bare
    # reserved envelope while member/chain faces refused.
    from src.common.catalog_value import _leet_reserved_refused
    if _leet_reserved_refused(cleaned) or squashed.startswith(
            RESERVED_SPACE_PREFIXES):
        return ""
    try:
        cleaned.encode("utf-8")
    except UnicodeEncodeError:
        return ""
    compact = "".join(
        ch for ch in cleaned
        if ch != " " and ch not in JOINER_CHARS
        and unicodedata.category(ch) not in NONSPACING_ENCLOSING_MARK_CATEGORIES)
    if len(compact) >= 8 and (contains_secret(cleaned)
                              or contains_secret(compact)):
        return ""
    return cleaned


def identity_set(value: Any, name: str) -> set:
    """Judged spaces/allowlist set for define; garbage raises.

    Exact set/frozenset/list/tuple only -- a bare string is never
    widened to characters, a dict/generator/evil iterable never
    consumed, entries are judged identities, size is capped.
    """
    if value is None:
        return set()
    if type(value) not in (set, frozenset, list, tuple):
        raise ValueError(f"{name} must be a set of names")
    if len(value) > MAX_ITEMS:
        raise ValueError(f"{name} has too many entries")
    out = set()
    for item in value:
        text = identity(item)
        if not text:
            raise ValueError(f"{name} entries must be real names")
        out.add(text)
    return out


def approval(value: Any) -> bool:
    """Exact approval flag for define; garbage raises."""
    if type(value) is not bool:
        raise ValueError("approval_required must be a boolean")
    return value


def stored_set(value: Any) -> Optional[set]:
    """Judged copy of a stored spaces/allowlist, or None.

    None means the stored shape is garbage (bare string, dict,
    oversized, non-container): callers must fail closed -- an
    allowlist matches nobody and a Space scope matches no Space,
    never widening to unrestricted. Exact containers scan at
    most MAX_ITEMS entries; evil/secret entries drop.
    """
    if type(value) not in (set, frozenset, list, tuple):
        return None
    if len(value) > MAX_ITEMS:
        return None
    out = set()
    for item in value:
        text = identity(item)
        if text:
            out.add(text)
    return out


def stored_approval(value: Any) -> bool:
    """Stored approval flag read: exact bool only, else False."""
    return value if type(value) is bool else False
