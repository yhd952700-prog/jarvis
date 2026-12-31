"""User-perceived character single exit, backed by uniseg.

uniseg (MIT) is the sole authority for grapheme-cluster
segmentation in Jarvis -- counting, splitting and slicing text
by what a person sees as one character (family emoji, flags,
combining marks stay whole) instead of by code points; callers
must not hand-roll cluster rules or import uniseg elsewhere.
Display width stays with the wcwidth/rich path and text repair
stays with ftfy -- different jobs, no dual authority. The
grapheme/graphemeu libraries were rejected this round: old
Unicode data / no licence file in the wheel, and graphemeu
splits a flag after a line break (blind-draw evidence).
Fail-closed: non-str text, text over the size cap and
bool/non-int/negative slice bounds return None, never raise.
Daily entry (workbench) is still owed -- this exit alone is not
a user-facing completion.
"""
from __future__ import annotations

from uniseg.graphemecluster import grapheme_clusters
from src.common.policy_value import bounded_exact_text_or_none

__all__ = ["grapheme_count", "grapheme_slice", "grapheme_split"]

_MAX_CODEPOINTS = 100000


def _valid_text(value: object) -> str | None:
    return bounded_exact_text_or_none(value, _MAX_CODEPOINTS)


def _valid_bound(value: object) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return -1
    return value


def grapheme_split(value: object) -> list[str] | None:
    text = _valid_text(value)
    if text is None:
        return None
    try:
        return list(grapheme_clusters(text))
    except Exception:
        return None


def grapheme_count(value: object) -> int | None:
    parts = grapheme_split(value)
    if parts is None:
        return None
    return len(parts)


def grapheme_slice(
    value: object, start: object = None, end: object = None
) -> str | None:
    lo = _valid_bound(start)
    hi = _valid_bound(end)
    if lo == -1 or hi == -1:
        return None
    parts = grapheme_split(value)
    if parts is None:
        return None
    return "".join(parts[lo:hi])
