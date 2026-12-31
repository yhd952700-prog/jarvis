"""Emoji identification/conversion single exit, backed by emoji.

emoji (BSD-3-Clause) is the sole authority for recognising
emoji sequences in text and converting between emoji and
``:shortcode:`` names (family ZWJ sequences, regional-indicator
flags, variation selectors and skin tones are one emoji, not
several); callers must not hand-roll emoji tables or import
emoji elsewhere. Grapheme segmentation stays with uniseg,
language identification with py3langid, display width with
wcwidth/rich and text repair with ftfy -- different jobs, no
dual authority. jaconv (MIT, Japanese kana conversion) was
considered this round and deferred as a narrower category.
Fail-closed: non-str or oversized input returns None, never
raises. Daily entry (workbench) is still owed -- this exit
alone is not a user-facing completion.
"""
from __future__ import annotations

import emoji
from src.common.policy_value import bounded_exact_text_or_none

__all__ = [
    "demojize_text",
    "emojize_text",
    "list_emojis",
    "strip_emojis",
]

_MAX_CODEPOINTS = 100000


def _valid_text(value: object) -> str | None:
    return bounded_exact_text_or_none(value, _MAX_CODEPOINTS)


def list_emojis(
    value: object,
) -> list[tuple[int, int, str, str]] | None:
    """(start, end, emoji, shortcode-name) per emoji sequence."""
    text = _valid_text(value)
    if text is None:
        return None
    try:
        found = emoji.emoji_list(text)
        return [
            (
                item["match_start"],
                item["match_end"],
                item["emoji"],
                emoji.demojize(item["emoji"]).strip(":"),
            )
            for item in found
        ]
    except Exception:
        return None


def demojize_text(value: object) -> str | None:
    text = _valid_text(value)
    if text is None:
        return None
    try:
        return emoji.demojize(text)
    except Exception:
        return None


def emojize_text(value: object) -> str | None:
    text = _valid_text(value)
    if text is None:
        return None
    try:
        return emoji.emojize(text)
    except Exception:
        return None


def strip_emojis(value: object) -> str | None:
    text = _valid_text(value)
    if text is None:
        return None
    try:
        return emoji.replace_emoji(text, replace="")
    except Exception:
        return None
