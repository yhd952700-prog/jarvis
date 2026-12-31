"""Japanese kana conversion single exit, backed by jaconv.

jaconv (MIT) is the sole authority for hiragana/katakana
conversion, kana-to-romaji transcription and fullwidth/
halfwidth conversion of Japanese text; callers must not
hand-roll kana tables or import jaconv elsewhere. Grapheme
segmentation stays with uniseg, language identification with
py3langid, emoji conversion with emoji and display width with
wcwidth/rich -- different jobs, no dual authority.
Fail-closed: non-str or oversized input returns None, never
raises. Daily entry (workbench) is still owed -- this exit
alone is not a user-facing completion.
"""
from __future__ import annotations

import jaconv
from src.common.policy_value import bounded_exact_text_or_none

__all__ = [
    "hiragana_to_katakana",
    "kana_to_romaji",
    "katakana_to_hiragana",
    "to_fullwidth",
    "to_halfwidth",
]

_MAX_CODEPOINTS = 100000


def _valid_text(value: object) -> str | None:
    return bounded_exact_text_or_none(value, _MAX_CODEPOINTS)


def hiragana_to_katakana(value: object) -> str | None:
    text = _valid_text(value)
    if text is None:
        return None
    try:
        return jaconv.hira2kata(text)
    except Exception:
        return None


def katakana_to_hiragana(value: object) -> str | None:
    text = _valid_text(value)
    if text is None:
        return None
    try:
        return jaconv.kata2hira(text)
    except Exception:
        return None


def kana_to_romaji(value: object) -> str | None:
    text = _valid_text(value)
    if text is None:
        return None
    try:
        return jaconv.kana2alphabet(text)
    except Exception:
        return None


def to_halfwidth(value: object) -> str | None:
    text = _valid_text(value)
    if text is None:
        return None
    try:
        return jaconv.z2h(text, ascii=True, digit=True)
    except Exception:
        return None


def to_fullwidth(value: object) -> str | None:
    text = _valid_text(value)
    if text is None:
        return None
    try:
        return jaconv.h2z(text, ascii=True, digit=True)
    except Exception:
        return None
