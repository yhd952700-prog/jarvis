"""Phonetic encoding single exit, backed by jellyfish (MIT).

jellyfish is the sole authority for phonetic codes (Soundex,
Metaphone, NYSIIS, Match Rating codex) in Jarvis; callers must not
import jellyfish elsewhere and must not hand-roll phonetic rules.
String distance/similarity stays with RapidFuzz (fuzzy_match);
this exit exposes phonetic encoding only, no dual authority.
Fail-closed: non-string, empty, letter-free, oversized input or
unknown algorithm returns None, never raises. Daily entry
(workbench) is still owed -- this exit alone is not a
user-facing completion.
"""
from __future__ import annotations

import jellyfish

__all__ = ["phonetic_code"]

_MAX_LEN = 256
_ALGORITHMS = {
    "soundex": jellyfish.soundex,
    "metaphone": jellyfish.metaphone,
    "nysiis": jellyfish.nysiis,
    "mrc": jellyfish.match_rating_codex,
}


def phonetic_code(word: object, algorithm: object = "soundex") -> str | None:
    """Phonetic code for word, or None on any failure."""
    if not isinstance(word, str) or not isinstance(algorithm, str):
        return None
    func = _ALGORITHMS.get(algorithm)
    if func is None or not word or len(word) > _MAX_LEN:
        return None
    if not any(ch.isalpha() for ch in word):
        return None
    try:
        code = func(word)
    except Exception:
        return None
    return code if isinstance(code, str) and code else None
