"""Search-query text judgement: the single authority.

Substring search used ``.lower()`` with no Unicode normalization,
so a decomposed-accent query never matched composed text and
``straße`` never matched ``STRASSE``; LIKE wildcard escaping was
hand-copied in seven places.  All query folding and LIKE literal
escaping goes through here.

Folding is NFC + casefold.  ``find_folded`` maps a folded match
back to original offsets (casefold can expand a character, e.g.
ß -> ss, so folded indexes are not original indexes).
"""

from __future__ import annotations

import unicodedata
from typing import Optional, Tuple

#: Default cap for a user search query at API boundaries.
MAX_QUERY_LENGTH = 2000
#: A LIKE literal longer than this is not a literal.
MAX_LIKE_LENGTH = 10000


def fold_text(text: object) -> str:
    """NFC + casefold a haystack (no stripping).

    Non-strings read empty, never str()-coerced into a repr
    that could match literal text.  Exact str only
    (query-check-c): a str subclass hook never runs.
    """
    if type(text) is not str:
        return ""
    return unicodedata.normalize("NFC", text).casefold()


def fold_query(query: object) -> str:
    """Normalize a user query: strip, NFC, casefold."""
    if type(query) is not str:
        return ""
    return fold_text(query.strip())


def contains_folded(haystack: object, folded_needle: str) -> bool:
    """True when the already-folded needle occurs in the haystack."""
    # Garbage needle never crashes and never matches
    # everything (query-check-c); empty needle still does.
    if type(folded_needle) is not str:
        return False
    if not folded_needle:
        return True
    return folded_needle in fold_text(haystack)


def find_folded(
    text: str, folded_needle: str
) -> Optional[Tuple[int, int]]:
    """Original (start, end) span of the folded needle, or None."""
    if type(folded_needle) is not str:
        return None
    if not folded_needle:
        return (0, 0)
    folded_chars = []
    origins = []
    for index, char in enumerate(text if type(text) is str else ""):
        folded = unicodedata.normalize("NFC", char).casefold()
        # NFC per character misses cross-character composition
        # (e + combining acute); compose with the previous char
        # when it merges into one code point.
        if folded_chars and unicodedata.combining(char):
            merged = unicodedata.normalize(
                "NFC", text[origins[-1]] + char).casefold()
            if len(merged) == 1:
                folded_chars[-1] = merged
                continue
        for folded_char in folded:
            folded_chars.append(folded_char)
            origins.append(index)
    folded_text = "".join(folded_chars)
    start = folded_text.find(folded_needle)
    if start < 0:
        return None
    end = start + len(folded_needle)
    return (origins[start], origins[end - 1] + 1)


def like_escape(value: object) -> str:
    """Escape a literal for SQL LIKE ... ESCAPE '\\'.

    Non-strings raise: a repr pattern would match literal
    text the caller never asked for, and an empty pattern
    in a contains search would match every row.
    """
    if type(value) is not str:
        raise TypeError("like_escape requires str")
    if len(value) > MAX_LIKE_LENGTH:
        raise ValueError("like_escape literal too long")
    return (
        value
        .replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )


def like_contains_pattern(value: object) -> str:
    """LIKE pattern matching the literal anywhere."""
    return f"%{like_escape(value)}%"


def like_prefix_pattern(value: object) -> str:
    """LIKE pattern matching only strings starting with the literal."""
    return f"{like_escape(value)}%"
