"""Bi-temporal fact window judgement sole authority.

Graphiti audit 20261229 (getzep/graphiti, Apache-2.0 design learned,
no code copied): a fact carries two clocks -- valid time
(valid_at/invalid_at, when it was true in the world) and transaction
time (created_at/expired_at, when the system learned/retired it).
Contradiction invalidates, never deletes: history stays answerable
as-of a moment, but an invalidated or superseded fact must never
inject as current belief. Jarvis had recall stamps but no such
window authority, so a stale fact could read as current forever.
Garbage or inverted windows read None, never current.
"""
from typing import Any, Optional

from src.common.memory_value import judged_recall_moment


def _window(start: Any, end: Any):
    """(start, end) aware UTC or None; end may stay None (open)."""
    judged_start = judged_recall_moment(start)
    if judged_start is None:
        return None
    if end is None:
        return judged_start, None
    judged_end = judged_recall_moment(end)
    if judged_end is None or judged_end <= judged_start:
        return None
    return judged_start, judged_end


def judged_temporal_fact(valid_at: Any, invalid_at: Any,
                         created_at: Any, expired_at: Any,
                         at: Any) -> Optional[dict]:
    """Judge a fact as-of a moment on both clocks, or None.

    true_at_moment: valid window covers the moment.
    believed_at_moment: transaction window covers the moment.
    current: both -- only then may it inject as current belief.
    """
    valid = _window(valid_at, invalid_at)
    known = _window(created_at, expired_at)
    moment = judged_recall_moment(at)
    if valid is None or known is None or moment is None:
        return None
    true_then = valid[0] <= moment and (
        valid[1] is None or moment < valid[1])
    believed_then = known[0] <= moment and (
        known[1] is None or moment < known[1])
    return {"true_at_moment": true_then,
            "believed_at_moment": believed_then,
            "current": true_then and believed_then}


def fact_may_inject_current(valid_at: Any, invalid_at: Any,
                            created_at: Any, expired_at: Any,
                            at: Any) -> bool:
    """Re-judge before injection; stored stamps are never trusted."""
    judged = judged_temporal_fact(
        valid_at, invalid_at, created_at, expired_at, at)
    return judged is not None and judged["current"]
