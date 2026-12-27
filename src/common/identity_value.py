"""Identity body judgement (identity-check 2026-12-26).

Single authority for the identity *body* fields -- permission
strings and collections, scope names, metadata shape and the
human display name. Principal naming itself stays with
``principal_names``; this module never re-judges who someone is,
only what an identity record may carry.

Defects this closes: a bare-string ``permissions="readwrite"``
landed verbatim, so ``check_permission`` answered by substring
(``"rea"`` held) and ``grant_permission`` crashed on
``str.add``; seed/backup rows turned the same string into
one-character permissions via ``set(...)``; garbage scope
landed and later crashed ``scope.value`` / ``scope_order[...]``
on read faces (gateway identity view included); non-dict
metadata crashed ``AgentIdentity.namespace``; display names
landed unbounded with newlines. Write faces refuse (None),
legacy read faces keep valid entries only -- never str()-ified,
never character-split.
"""
from __future__ import annotations

import unicodedata
from typing import Any, Dict, Optional, Set

from src.common.profile_value import judge_single_line

#: Permission strings in the wild are ``<action>:<domain>`` well
#: under this; the bound only refuses abuse/garbage.
MAX_PERMISSION_CHARS = 128
#: A real identity holds a handful of permissions; a collection
#: past this is a caller bug, refused whole on write faces.
MAX_PERMISSIONS = 256
MAX_METADATA_KEYS = 64
MAX_METADATA_KEY_CHARS = 128
#: Same cap as the Bot profile name field (profile_value).
MAX_DISPLAY_NAME_CHARS = 64

_SCOPE_NAMES = frozenset(f"L{i}" for i in range(8))


def permission_or_none(value: Any) -> Optional[str]:
    """One permission string, trimmed, or None when invalid."""
    judged = judge_single_line(value, MAX_PERMISSION_CHARS)
    if not judged:
        return None
    return judged


def permissions_or_none(value: Any) -> Optional[Set[str]]:
    """Strict write-face permission collection, or None.

    ``None`` means no permissions. A bare string/bytes/dict is
    NOT a collection -- ``"readwrite"`` used to land verbatim
    (substring checks) or character-split via ``set(...)``.
    Any invalid entry refuses the whole write, retryable.
    """
    if value is None:
        return set()
    if isinstance(value, (str, bytes, dict)):
        return None
    try:
        items = list(value)
    except TypeError:
        return None
    if len(items) > MAX_PERMISSIONS:
        return None
    out: Set[str] = set()
    for item in items:
        judged = permission_or_none(item)
        if judged is None:
            return None
        out.add(judged)
    return out


def permissions_or_empty(value: Any) -> Set[str]:
    """Legacy read face: valid entries only, fail-closed.

    A bare string reads empty (never its characters, never a
    guessed single grant); non-string entries are dropped, not
    str()-ified into repr permissions.
    """
    if value is None or isinstance(value, (str, bytes, dict)):
        return set()
    try:
        items = list(value)[:MAX_PERMISSIONS]
    except TypeError:
        return set()
    out: Set[str] = set()
    for item in items:
        judged = permission_or_none(item)
        if judged is not None:
            out.add(judged)
    return out


def scope_name_or_none(value: Any) -> Optional[str]:
    """Canonical ``L0``..``L7`` scope name, or None when invalid.

    Accepts the enum (its ``value``), and case/whitespace
    spellings of the name. Anything else -- ``"L9"``, ``3``,
    ``True`` -- is invalid, never defaulted to a wider scope.
    """
    raw = getattr(value, "value", value)
    if not isinstance(raw, str):
        return None
    name = raw.strip().upper()
    return name if name in _SCOPE_NAMES else None


def metadata_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Identity metadata mapping, or None when the shape is bad.

    ``None`` means empty. Keys must be bounded single-line
    strings; values are the caller's JSON-ish facts and are not
    re-judged here. A non-dict used to land and crash
    ``namespace`` on every later read.
    """
    if value is None:
        return {}
    if not isinstance(value, dict) or len(value) > MAX_METADATA_KEYS:
        return None
    for key in value:
        if judge_single_line(key, MAX_METADATA_KEY_CHARS) in (None, ""):
            return None
        if any(unicodedata.category(ch) in ("Cf", "Cs")
               and ch not in ("\u200c", "\u200d") for ch in key):
            return None
    return dict(value)


def display_name_or_none(value: Any) -> Optional[str]:
    """Human display name: trimmed single line, "" unset, None bad."""
    return judge_single_line(value, MAX_DISPLAY_NAME_CHARS)


#: Resolution/mapping faces (identity-check-b): ids, names,
#: owners and refs are bounded single-line text. A container /
#: bool / int used to str()-ify into an identity ("['x']",
#: "True", "123") and match a real record by repr.
MAX_IDENTITY_TEXT_CHARS = 256
MAX_IDENTITY_ROWS = 10000


def identity_text_or_empty(value: Any) -> str:
    """Valid identity text trimmed, garbage reads "" (no match)."""
    judged = judge_single_line(value, MAX_IDENTITY_TEXT_CHARS)
    return judged if judged is not None else ""


def identity_rows_or_empty(value: Any) -> list:
    """Record collection, or [] for bare string/dict/garbage.

    A bare string used to iterate character rows and a dict its
    keys; neither is a record collection.
    """
    if value is None or isinstance(value, (str, bytes, dict)):
        return []
    try:
        return list(value)[:MAX_IDENTITY_ROWS]
    except TypeError:
        return []


def principals_or_empty(value: Any) -> list:
    """Visible-principal list: valid text only, deduped in order.

    A bare string used to character-split into one-letter
    principals ("alice" -> a/l/i/c/e).
    """
    out: list = []
    for item in identity_rows_or_empty(value):
        judged = identity_text_or_empty(item)
        if judged and judged not in out:
            out.append(judged)
    return out


def account_row_text_or_default(value: Any, default: str = "") -> str:
    """Stored account-row text: bounded single line (64).

    Garbage/container reads the default instead of riding a
    repr (secret included) into the row / canonical tag.
    """
    judged = judge_single_line(value, 64)
    return judged if judged else default
