"""Terminal display width via wcwidth (MIT).

Single exit point: East-Asian wide / combining / emoji display
width delegates to the mature ``wcwidth`` library (MIT, Copyright
(c) 2014 Jeff Quast) instead of hand-written unicodedata tables.
Promoted from transitive (ftfy/rich) to direct dependency
2026-12-30 patrol takeover73; verified by real install/run
(0.9.6 isolated target: 中文a=5, combining acute=0).
Fail-closed: missing library, non-str/oversized text, lone
surrogates, or control characters (upstream wcswidth returns -1,
which callers could silently treat as a width) -> None, never a
fabricated width.
"""
from __future__ import annotations

_MAX_TEXT = 20000


def _checked(text: object) -> str | None:
    if type(text) is not str or len(text) > _MAX_TEXT:
        return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return text


def _wcwidth():
    try:
        import wcwidth
    except Exception:
        return None
    return wcwidth


def text_width(text: object) -> int | None:
    """Display columns of text; None on garbage/control input."""
    checked = _checked(text)
    if checked is None:
        return None
    lib = _wcwidth()
    if lib is None:
        return None
    try:
        width = lib.wcswidth(checked)
    except Exception:
        return None
    if width < 0:
        return None
    return width


def char_width(char: object) -> int | None:
    """Display columns of one character; None on garbage input."""
    checked = _checked(char)
    if checked is None or len(checked) != 1:
        return None
    lib = _wcwidth()
    if lib is None:
        return None
    try:
        width = lib.wcwidth(checked)
    except Exception:
        return None
    if width < 0:
        return None
    return width
