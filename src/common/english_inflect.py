"""English inflection via inflect (MIT).

Single exit point: plural/singular nouns and number-to-words
delegate to the mature ``inflect`` library (MIT License) instead
of hand-rolled plural rules. Verified by real install/run
2026-12-29 (7.6.0: child->children, 2026->'two thousand and
twenty-six'). Fail-closed: missing library or garbage input ->
None, never a fabricated form.
"""
from __future__ import annotations

from typing import Optional

_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        import inflect

        _engine = inflect.engine()
    return _engine


def plural_noun(word: object, count: object = None) -> Optional[str]:
    """'child' -> 'children'; ('person', 1) -> 'person'. Garbage -> None."""
    if not isinstance(word, str) or not word.strip():
        return None
    if count is not None and (
        isinstance(count, bool) or not isinstance(count, (int, float))
    ):
        return None
    try:
        out = _get_engine().plural_noun(word.strip(), count)
    except Exception:
        return None
    return out if isinstance(out, str) and out else None


def singular_noun(word: object) -> Optional[str]:
    """'children' -> 'child'. Garbage/already-singular -> None."""
    if not isinstance(word, str) or not word.strip():
        return None
    try:
        out = _get_engine().singular_noun(word.strip())
    except Exception:
        return None
    return out if isinstance(out, str) and out else None


def number_words(number: object) -> Optional[str]:
    """2026 -> 'two thousand and twenty-six'. Garbage -> None."""
    if isinstance(number, bool) or not isinstance(number, int):
        return None
    try:
        out = _get_engine().number_to_words(number)
    except Exception:
        return None
    return out if isinstance(out, str) and out else None
