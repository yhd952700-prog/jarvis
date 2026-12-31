"""Market/share-package shape judgement sole authority (market-check).

The skill share package is the marketplace surface: garbage shapes must
fail closed, containers must never be stringified into signed manifests
or zip entry names, an infinite/NaN size cap must never disable the
zip-bomb gate, and duplicate JSON keys must never let a second value
win. Exact types only; subclass hooks never run.
"""
from __future__ import annotations

import json
import unicodedata
from typing import Any, Optional
from src.common.policy_value import int_in_range_or_none, DOT_SEGMENTS
from src.common.policy_value import EMPTY_DOT_SEGMENTS
from src.common.policy_value import CONTROL_FORMAT_SEPARATOR_CATEGORIES
from src.common.policy_value import TRAILING_DOT_OR_SPACE

__all__ = [
    "share_text", "share_skill_id", "share_relpath", "share_files",
    "share_trusted", "share_max_total", "share_blob", "share_manifest",
]

_MAX_FILES = 10000
_MAX_TOTAL = 512 * 1024 * 1024
_MAX_MANIFEST = 1024 * 1024


def _clean(value: Any, limit: int) -> Optional[str]:
    if type(value) is not str or not value or len(value) > limit:
        return None
    for ch in value:
        if unicodedata.category(ch) in CONTROL_FORMAT_SEPARATOR_CATEGORIES:
            return None
    return value


def share_text(value: Any, limit: int = 500) -> Optional[str]:
    """Bounded exact single-line text or None."""
    if type(limit) is not int:
        return None
    return _clean(value, limit)


def share_skill_id(value: Any) -> Optional[str]:
    text = _clean(value, 128)
    if text is None or "/" in text or "\\" in text or text in DOT_SEGMENTS:
        return None
    if text != text.strip() or text.endswith(TRAILING_DOT_OR_SPACE):
        return None
    return text


def share_relpath(value: Any) -> Optional[str]:
    text = _clean(value, 512)
    if text is None or "\\" in text or text.startswith("/"):
        return None
    for part in text.split("/"):
        if part in EMPTY_DOT_SEGMENTS or ":" in part:
            return None
        if part.endswith(TRAILING_DOT_OR_SPACE):
            return None
    return text


def share_files(value: Any) -> Optional[dict]:
    """Exact dict of relpath -> exact bytes, bounded count/total."""
    if type(value) is not dict or not value or len(value) > _MAX_FILES:
        return None
    total = 0
    out = {}
    for rel, data in value.items():
        judged = share_relpath(rel)
        if judged is None or type(data) is not bytes:
            return None
        total += len(data)
        if total > _MAX_TOTAL:
            return None
        out[judged] = data
    return out


def share_trusted(value: Any) -> set:
    """Trusted fingerprints: real collection of exact hex64 only.

    A bare string is one fingerprint typed wrong, never a collection
    of characters; garbage items are dropped, empty reads untrusted.
    """
    if type(value) not in (set, frozenset, list, tuple):
        return set()
    out = set()
    for item in list(value)[:1024]:
        if type(item) is str:
            text = item.strip().lower()
            if len(text) == 64 and all(c in "0123456789abcdef"
                                       for c in text):
                out.add(text)
    return out


def share_max_total(value: Any) -> Optional[int]:
    return int_in_range_or_none(value, 1, 2 ** 31)


def share_blob(value: Any) -> Optional[bytes]:
    if type(value) is not bytes or len(value) > _MAX_TOTAL:
        return None
    return value


def share_manifest(raw: Any) -> Optional[dict]:
    """Strict manifest JSON: bounded, no duplicate keys, no NaN."""
    if type(raw) is not bytes or len(raw) > _MAX_MANIFEST:
        return None

    from src.common.json_codec import strict_object_pairs as no_dupes, finite_parse_float

    def no_const(_name):
        raise ValueError("constant")

    try:
        parsed = json.loads(raw.decode("utf-8"),
                            object_pairs_hook=no_dupes,
                            parse_constant=no_const, parse_float=finite_parse_float)
    except (UnicodeDecodeError, ValueError, RecursionError):
        return None
    return parsed if type(parsed) is dict else None
