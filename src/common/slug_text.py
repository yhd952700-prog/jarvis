"""URL/filename slug via python-slugify (MIT).

Single exit point: slug generation delegates to the mature
``python-slugify`` library (MIT, Copyright (c) Val Neekman @
Neekware Inc.) instead of hand-rolled transliteration/regex.
Verified by real install/run 2026-12-29 (10.0.1, Chinese input
romanised). Fail-closed: missing library, non-string or empty
result -> None, never a fabricated slug.
"""
from __future__ import annotations

from typing import Optional


def slug_text(text: object) -> Optional[str]:
    """'Héllo 我的 文件' -> 'hello-wo-de-wen-jian'. Garbage -> None."""
    if not isinstance(text, str) or not text.strip():
        return None
    try:
        from slugify import slugify
    except Exception:
        return None
    try:
        out = slugify(text)
    except Exception:
        return None
    return out or None
