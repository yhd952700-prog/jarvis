"""Text language identification single exit, backed by py3langid.

py3langid (BSD-3-Clause, langid.py fork) is the sole authority
for identifying which language a piece of text is written in
(140 languages, offline Naive Bayes model shipped in the
wheel); callers must not hand-roll language guessing or import
py3langid elsewhere. Grapheme segmentation stays with uniseg,
display width with wcwidth/rich and text repair with ftfy --
different jobs, no dual authority. Rejected this round:
langdetect (Apache-2.0, but blind draw misread Traditional
Chinese as Korean) and lingua-language-detector (Apache-2.0,
accurate incl. Malay vs Indonesian, but 292MB installed --
formal-package bloat). Known limits, stated not hidden: very
short text is unreliable, and close languages can confuse
(Malay text may rank as Indonesian). Fail-closed: non-str,
oversized, letter-free text and bool/non-int/out-of-range
limits return None, never raise. Daily entry (workbench) is
still owed -- this exit alone is not a user-facing completion.
"""
from __future__ import annotations

import math

import py3langid

__all__ = ["detect_language", "detect_languages"]

_MAX_CODEPOINTS = 100000
_MAX_LIMIT = 10


def _valid_text(value: object) -> str | None:
    if not isinstance(value, str) or len(value) > _MAX_CODEPOINTS:
        return None
    if not any(ch.isalpha() for ch in value):
        return None
    return value


def detect_languages(
    value: object, limit: object = 3
) -> list[tuple[str, float]] | None:
    text = _valid_text(value)
    if text is None:
        return None
    if isinstance(limit, bool) or not isinstance(limit, int):
        return None
    if limit < 1 or limit > _MAX_LIMIT:
        return None
    try:
        ranked = py3langid.rank(text)
    except Exception:
        return None
    if not ranked:
        return None
    scores = [score for _, score in ranked]
    if not all(math.isfinite(score) for score in scores):
        return None
    # rank() scores are log-probabilities; normalise with a
    # numerically stable softmax over all candidates.
    top = max(scores)
    denom = sum(math.exp(score - top) for score in scores)
    if denom <= 0 or not math.isfinite(denom):
        return None
    return [
        (lang, math.exp(score - top) / denom)
        for lang, score in ranked[:limit]
    ]


def detect_language(value: object) -> tuple[str, float] | None:
    ranked = detect_languages(value, limit=1)
    if not ranked:
        return None
    return ranked[0]
