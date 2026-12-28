"""Vision/perception shape judgement sole authority (vision-check).

Perception inputs and records are caller/engine data surfaces:
keywords as a bare string were split into characters, non-text
input was str()-ified into a repr that then read UNDERSTOOD,
a bad image raised ValueError and killed the whole batch,
modality garbage rode into source/provenance as a repr, and
Observation/WorldModel direct shapes crashed or aliased.
Judgement of entity/state/confidence/combine stays with the
TS core ``sidecar/src/perception-judgement.ts``; this module
only judges shapes.  Single-line text delegates to
``policy_value``, confidence to ``ocr_value``, deep copy to
``crm_value`` -- no second copy of those judgements.
"""
from __future__ import annotations

import re
from typing import Any, List, Optional

from src.common.crm_value import crm_deep_copy
from src.common.ocr_value import ocr_confidence_or_zero
from src.common.policy_value import single_line_text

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
    """Modality token: strip/lower, closed token shape, else None."""
    if not isinstance(value, str):
        return None
    text = value.strip().lower()
    return text if _MODALITY_RE.fullmatch(text) else None


def label_or_empty(value: Any, cap: int = MAX_LABEL_CHARS) -> str:
    """Bounded single-line label; containers read empty, never repr."""
    return single_line_text(value, cap)


def keywords_or_empty(value: Any) -> List[str]:
    """Bare string is one keyword; garbage entries are skipped.

    Lower-cased, stripped, de-duplicated in order, capped.
    Empty keywords never match (they previously became the
    entity with a hit count of len(text)+1).
    """
    if isinstance(value, str):
        entries: Any = [value]
    elif isinstance(value, (list, tuple, set, frozenset)):
        entries = value
    else:
        return []
    out: List[str] = []
    seen = set()
    for entry in entries:
        if not isinstance(entry, str):
            continue
        word = single_line_text(entry, MAX_KEYWORD_CHARS).lower()
        if word and word not in seen:
            seen.add(word)
            out.append(word)
            if len(out) >= MAX_KEYWORDS:
                break
    return out


def text_or_empty(value: Any) -> str:
    """Text input: str as-is, bytes decoded, anything else empty.

    None/list/dict/number previously str()-ified into a repr
    that read UNDERSTOOD with a fabricated word count.
    """
    if isinstance(value, str):
        return value[:MAX_TEXT_CHARS]
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value).decode(
            "utf-8", "replace")[:MAX_TEXT_CHARS]
    return ""


def bytes_or_none(value: Any) -> Optional[bytes]:
    """Media bytes: bytes-like only, non-empty, size-capped."""
    if not isinstance(value, (bytes, bytearray, memoryview)):
        return None
    if not value or len(value) > MAX_BYTES:
        return None
    return bytes(value)


def confidence_or_zero(value: Any) -> float:
    """Confidence in [0, 1]; garbage reads 0 (ocr_value authority)."""
    return ocr_confidence_or_zero(value)


def filename_or_default(value: Any, default: str) -> str:
    """Bare filename only: no directories, no control characters."""
    text = single_line_text(value, MAX_LABEL_CHARS)
    text = text.replace("\\", "/").rsplit("/", 1)[-1].strip(" .")
    return text or default


def language_or_default(value: Any, default: str = "zh") -> str:
    """Language tag via locale_value sole authority; else default.

    Local regex copy (language-check 2026-12-28) ran evil str
    hooks and read fullwidth / zh_CN / zh-Hans-CN as garbage.
    """
    from src.common.locale_value import language_tag_or_none

    return language_tag_or_none(value) or default


def dict_or_empty(value: Any) -> dict:
    """Bounded JSON-native deep copy of a dict; else empty."""
    if not isinstance(value, dict):
        return {}
    copied = crm_deep_copy(value)
    return copied if isinstance(copied, dict) else {}


def relations_or_empty(value: Any) -> List[dict]:
    """Relation rows: dict rows only, deep-copied, capped."""
    if not isinstance(value, (list, tuple)):
        return []
    return [dict_or_empty(row) for row in value[:MAX_RELATIONS]
            if isinstance(row, dict)]


def deep_copy(value: Any) -> Any:
    """Read-surface deep copy (crm_value authority)."""
    return crm_deep_copy(value)


def space_id_or_empty(value: Any) -> str:
    """Space identity: text (legacy int id ok), never container repr."""
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    return single_line_text(value, 256)


def strict_int_or_none(value: Any) -> Optional[int]:
    """True int only: bool/float/str/container read None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def bound_int_or_none(value: Any) -> Optional[int]:
    """Dimension bound: true int or legacy digit string."""
    strict = strict_int_or_none(value)
    if strict is not None:
        return strict
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def allowed_formats_judged(value: Any, known: Any):
    """Allowed-format set judgement.

    A bare string is one format (previously split into
    characters); garbage entries read as bounded unknown
    labels, never container repr (a token dict rode into the
    error text).  Returns (frozenset, unknown_sorted).
    """
    if isinstance(value, str):
        entries: Any = [value]
    elif isinstance(value, (list, tuple, set, frozenset)):
        entries = value
    else:
        return frozenset(), ["<invalid>"]
    allowed = set()
    unknown = []
    for entry in entries:
        if isinstance(entry, str):
            name = entry.strip().upper()
            if name in known:
                allowed.add(name)
            elif name:
                unknown.append(single_line_text(name, 32))
        else:
            unknown.append("<invalid>")
    return frozenset(allowed), sorted(set(unknown))
