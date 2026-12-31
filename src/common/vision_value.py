"""Vision/perception shape judgement sole authority (vision-check).

Perception inputs and records are caller/engine data surfaces:
keywords as a bare string were split into characters, non-text
input was str()-ified into a repr that then read UNDERSTOOD,
a bad image raised ValueError and killed the whole batch,
modality garbage rode into source/provenance as a repr, and
Observation/WorldModel direct shapes crashed or aliased.
Judgement of entity/state/confidence/combine stays with the
TS core ``sidecar/src/perception-judgement.ts``; this module
only judges shapes.  Labels delegate to
``catalog_value``, confidence to ``ocr_value``, deep copy to
``crm_value`` -- no second copy of those judgements.
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import JOINER_NEWLINE_TAB_CHARS

import re
import unicodedata
from itertools import islice
from typing import Any, List, Optional

from src.common.crm_value import crm_deep_copy
from src.common.ocr_value import ocr_confidence_or_zero

MAX_ITEMS = 32
MAX_BYTES = 64 * 1024 * 1024
MAX_TEXT_CHARS = 1_000_000
MAX_KEYWORDS = 100
MAX_KEYWORD_CHARS = 128
MAX_LABEL_CHARS = 128
MAX_RELATIONS = 1000
MAX_EVENTS = 10000

_MODALITY_RE = re.compile(r"[a-z0-9][a-z0-9_-]{0,31}\Z")


def modality_or_none(value: Any) -> Optional[str]:
    """Modality token: one canonical spelling, closed shape.

    Label judgement delegates to catalog_value (vision-check-d):
    a fullwidth spelling is the same modality, a homoglyph /
    invisible / evil-subclass spelling is refused, never a
    second modality beside the real one.
    """
    from src.common.catalog_value import label_or_none

    judged = label_or_none(value, 32)
    if judged is None:
        return None
    text = judged.lower()
    return text if _MODALITY_RE.fullmatch(text) else None


def label_or_empty(value: Any, cap: int = MAX_LABEL_CHARS) -> str:
    """Bounded label, one canonical spelling (catalog authority).

    Fullwidth is the same label; homoglyph/invisible/pure-
    punctuation/secret labels read empty, never a shadow label.
    """
    from src.common.catalog_value import label_or_empty as _judged

    return _judged(value, cap)


def keywords_or_empty(value: Any) -> List[str]:
    """Bare string is one keyword; garbage entries are skipped.

    Exact containers only (evil iterators never run), scan
    bounded, each keyword canonicalised by the label authority
    so a fullwidth spelling de-duplicates with the real one;
    pure-punctuation/invisible keywords never match.
    """
    if type(value) is str:
        entries: Any = [value]
    elif type(value) in (list, tuple, set, frozenset):
        entries = islice(iter(value), 1000)
    else:
        return []
    out: List[str] = []
    seen = set()
    for entry in entries:
        word = label_or_empty(entry, MAX_KEYWORD_CHARS).lower()
        if word and word not in seen:
            seen.add(word)
            out.append(word)
            if len(out) >= MAX_KEYWORDS:
                break
    return out


def text_or_empty(value: Any) -> str:
    """Text input: exact str, exact bytes decoded, else empty.

    Evil str subclasses never ride; bidi/invisible format
    controls are stripped (newlines/tabs and ZWNJ/ZWJ keep)
    so perceived text cannot forge its display order.
    """
    if type(value) in (bytes, bytearray, memoryview):
        value = bytes(value).decode("utf-8", "replace")
    if type(value) is not str:
        return ""
    text = value[:MAX_TEXT_CHARS]
    return "".join(
        ch for ch in text
        if ch in JOINER_NEWLINE_TAB_CHARS
        or unicodedata.category(ch) not in UNSAFE_TEXT_CATEGORIES)


def bytes_or_none(value: Any) -> Optional[bytes]:
    """Media bytes: exact bytes-like only, non-empty, capped."""
    if type(value) not in (bytes, bytearray, memoryview):
        return None
    if not value or len(value) > MAX_BYTES:
        return None
    return bytes(value)


def confidence_or_zero(value: Any) -> float:
    """Confidence in [0, 1]; garbage reads 0 (ocr_value authority)."""
    return ocr_confidence_or_zero(value)


def filename_or_default(value: Any, default: str) -> str:
    """Bare filename only; Windows alias/reserved reads default.

    Separators (incl. fullwidth) drop directories, then the
    component judgement delegates to path_value: CON/ADS/
    trailing-dot aliases never name a different file on
    Windows than the one judged here (vision-check-d).
    """
    if type(value) is not str or len(value) > 1024:
        return default
    text = unicodedata.normalize("NFKC", value)
    text = text.replace("\\", "/").rsplit("/", 1)[-1].strip()
    from src.common.path_value import component_or_none

    return component_or_none(text) or default


def language_or_default(value: Any, default: str = "zh") -> str:
    """Language tag via locale_value sole authority; else default.

    Local regex copy (language-check 2026-12-28) ran evil str
    hooks and read fullwidth / zh_CN / zh-Hans-CN as garbage.
    """
    from src.common.locale_value import language_tag_or_default

    # Garbage default judged by the same authority
    # (language-check-c 2026-12-28), never verbatim.
    return language_tag_or_default(value, default)


def dict_or_empty(value: Any) -> dict:
    """Bounded JSON-native deep copy of a dict; else empty."""
    if type(value) is not dict:
        return {}
    copied = crm_deep_copy(value)
    return copied if isinstance(copied, dict) else {}


def relations_or_empty(value: Any) -> List[dict]:
    """Relation rows: dict rows only, deep-copied, capped."""
    if type(value) not in (list, tuple):
        return []
    return [dict_or_empty(row) for row in value[:MAX_RELATIONS]
            if type(row) is dict]


def deep_copy(value: Any) -> Any:
    """Read-surface deep copy (crm_value authority)."""
    return crm_deep_copy(value)


def space_id_or_empty(value: Any) -> str:
    """Space identity: one canonical spelling (label authority).

    Legacy exact int id ok; a fullwidth/NBSP spelling is the
    same Space, homoglyph/invisible/evil shapes read empty.
    """
    if type(value) is int:
        return str(value)
    return label_or_empty(value, 256)


def strict_int_or_none(value: Any) -> Optional[int]:
    """Exact int only: bool/float/str/subclass read None."""
    return value if type(value) is int else None


def bound_int_or_none(value: Any) -> Optional[int]:
    """Dimension bound: exact int or legacy digit string.

    Fullwidth digits canonicalise; an overlong digit string
    reads None instead of crashing int() conversion limits.
    """
    strict = strict_int_or_none(value)
    if strict is not None:
        return strict
    if type(value) is not str or len(value) > 64:
        return None
    text = unicodedata.normalize("NFKC", value).strip()
    if text.isascii() and text.isdigit() and len(text) <= 18:
        return int(text)
    return None


def allowed_formats_judged(value: Any, known: Any):
    """Allowed-format set judgement, one canonical spelling.

    A bare string is one format; a fullwidth spelling is the
    same format; exact containers only, scan bounded, garbage
    entries read as bounded unknown labels, never repr.
    Returns (frozenset, unknown_sorted).
    """
    if type(value) is str:
        entries: Any = [value]
    elif type(value) in (list, tuple, set, frozenset):
        entries = islice(iter(value), 1000)
    else:
        return frozenset(), ["<invalid>"]
    from src.common.policy_value import exact_str_member
    allowed = set()
    unknown = []
    for entry in entries:
        name = label_or_empty(entry, 32).upper()
        if name and exact_str_member(name, known):
            allowed.add(name)
        elif name:
            unknown.append(name)
        else:
            unknown.append("<invalid>")
    return frozenset(allowed), sorted(set(unknown))
