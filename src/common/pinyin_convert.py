"""Chinese-to-pinyin conversion via pypinyin (MIT).

Single exit point: turning Chinese text into pinyin (for search,
sorting and slug-style keys) delegates to the mature ``pypinyin``
library (MIT, Copyright (c) 2016 mozillazg, 闲耘) instead of a
hand-written character table. Verified by real install/run
2026-12-29 (0.56.0, isolated venv: 贾维斯工作台, polyphonic
重庆银行 and tone-marked 中文 really converted).
Fail-closed: missing library or garbage input -> None, never a
fabricated empty success. Empty text -> "".
"""
from __future__ import annotations

_MAX_CHARS = 10000


def _segments(text: object, *, tones: bool) -> list[str] | None:
    if isinstance(text, bool) or not isinstance(text, str):
        return None
    if len(text) > _MAX_CHARS:
        return None
    if not text:
        return []
    try:
        from pypinyin import Style, lazy_pinyin

        style = Style.TONE if tones else Style.NORMAL
        parts = lazy_pinyin(text, style=style)
    except Exception:
        return None
    if not isinstance(parts, list) or not all(
        isinstance(p, str) for p in parts
    ):
        return None
    return parts


def to_pinyin(text: object, *, tones: bool = False) -> str | None:
    """Return space-joined pinyin for ``text``; garbage -> None."""
    parts = _segments(text, tones=tones)
    if parts is None:
        return None
    return " ".join(parts)


def pinyin_initials(text: object) -> str | None:
    """Return pinyin first letters (search initials); garbage -> None."""
    parts = _segments(text, tones=False)
    if parts is None:
        return None
    return "".join(p[0] for p in parts if p and p[0].isalpha())
