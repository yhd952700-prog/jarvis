"""Keyword extraction/replacement via flashtext (MIT).

Single exit point: scanning text for a known keyword set (with
aliases) delegates to the mature ``flashtext`` library (MIT,
Copyright (c) 2017 Vikash Singh) instead of hand-written substring
loops or regex alternations. Verified by real install/run
2026-12-29 (2.7, isolated venv: Chinese keywords, English aliases
and case-insensitive matches really extracted/replaced).
Fail-closed: missing library, garbage text/keywords, or an empty
keyword set -> None, never a fabricated empty success.
"""
from __future__ import annotations

_MAX_KEYWORDS = 10000


def _processor(keywords: object, *, case_sensitive: bool):
    """Build a KeywordProcessor, or None on garbage input."""
    try:
        from flashtext import KeywordProcessor
    except Exception:
        return None
    processor = KeywordProcessor(case_sensitive=case_sensitive)
    count = 0
    if isinstance(keywords, dict):
        if not keywords:
            return None
        for key, value in keywords.items():
            if not isinstance(key, str) or not key.strip():
                return None
            if isinstance(value, (list, tuple)):
                # {clean_name: [variant, ...]} (flashtext dict form)
                if not value:
                    return None
                for variant in value:
                    if not isinstance(variant, str) or not variant.strip():
                        return None
                    processor.add_keyword(variant, key)
                    count += 1
            elif isinstance(value, str):
                if not value.strip():
                    return None
                # {keyword: clean_name}
                processor.add_keyword(key, value)
                count += 1
            else:
                return None
    elif isinstance(keywords, (list, tuple, set, frozenset)):
        if not keywords:
            return None
        for word in keywords:
            if not isinstance(word, str) or not word.strip():
                return None
            processor.add_keyword(word)
            count += 1
    else:
        return None
    if count == 0 or count > _MAX_KEYWORDS:
        return None
    return processor


def extract_keywords(
    text: object, keywords: object, *, case_sensitive: bool = False
) -> list[str] | None:
    """Return clean keyword names found in ``text``, in order.

    ``keywords`` is an iterable of words or a ``{keyword: clean}``
    alias mapping. Garbage input -> None; no match -> [].
    """
    if isinstance(text, bool) or not isinstance(text, str):
        return None
    processor = _processor(
        keywords, case_sensitive=case_sensitive
    )
    if processor is None:
        return None
    if not text:
        return []
    try:
        return list(processor.extract_keywords(text))
    except Exception:
        return None


def replace_keywords(
    text: object, keywords: object, *, case_sensitive: bool = False
) -> str | None:
    """Replace keyword variants in ``text`` with their clean names.

    ``keywords`` is ``{clean: [variant, ...]}`` or
    ``{keyword: clean}``. Garbage input -> None.
    """
    if isinstance(text, bool) or not isinstance(text, str):
        return None
    processor = _processor(
        keywords, case_sensitive=case_sensitive
    )
    if processor is None:
        return None
    if not text:
        return ""
    try:
        return str(processor.replace_keywords(text))
    except Exception:
        return None
