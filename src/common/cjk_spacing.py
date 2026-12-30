"""CJK/Latin text spacing via pangu.

Single exit point: inserting whitespace between CJK and half-width
characters delegates to ``pangu`` 7.0.0 (MIT License, Copyright
(c) 2013 Vinta, LICENSE original read; zero runtime dependencies),
instead of hand-written regexes at call sites. Added 2026-12-30
patrol takeover97; verified by real install/run (isolated target).
Simplified/traditional conversion stays with opencc
(``chinese_script``), pinyin with pypinyin, segmentation with jieba;
this exit is spacing only, no dual authority.

Fail-closed pitfalls measured upstream and blocked here: non-str
input raises TypeError leaking internals (``object of type ... has
no len()``), so inputs are type-checked (bool is not str) and every
upstream exception returns None, never a guessed string. Oversized
input is refused rather than scanned whole.
"""
from __future__ import annotations

from typing import Optional

_MAX_TEXT = 100_000


def _checked(text: object) -> Optional[str]:
    if type(text) is not str or len(text) > _MAX_TEXT:
        return None
    return text


def space_cjk_text(text: object) -> Optional[str]:
    """'中文abc' -> '中文 abc'. Garbage/oversized -> None."""
    checked = _checked(text)
    if checked is None:
        return None
    try:
        import pangu

        return str(pangu.space_text(checked))
    except Exception:
        return None


def has_proper_spacing(text: object) -> Optional[bool]:
    """True when CJK/half-width boundaries already spaced."""
    checked = _checked(text)
    if checked is None:
        return None
    try:
        import pangu

        return bool(pangu.has_proper_spacing(checked))
    except Exception:
        return None
