"""Query parameter judgement: the single authority (query-check-b).

List endpoints took ``offset`` with no upper bound, so
``offset=10**30`` reached SQLite ``OFFSET ?`` and OverflowErrored
(500); cross-bot memory search built one LIKE clause per query
term, so a long query crashed with "expression tree is too
large".  Offset judgement delegates to the pagination authority
(TS core, MAX_OFFSET); term capping lives here so query-building
call sites share one bound.
"""
from __future__ import annotations

from typing import Any, List

from .pagination import MAX_OFFSET, clamp_offset

#: Same term bound as knowledge query_terms (MAX_QUERY_TERMS).
MAX_QUERY_TERMS = 32
#: A single query term longer than this is not a term.
MAX_TERM_LENGTH = 256
#: Scan bound: a huge materialised list never scans forever.
MAX_TERM_SCAN = 10000


def query_offset(value: Any) -> int:
    """List offset clamped to [0, MAX_OFFSET]; garbage reads 0.

    Bool is never an offset.  Delegates to the pagination
    authority so the bound cannot drift from account_memory's
    ``le=1000000`` route cap.
    """
    if isinstance(value, bool):
        return 0
    return clamp_offset(value, max_offset=MAX_OFFSET)


def capped_query_terms(terms: Any, *, cap: int = MAX_QUERY_TERMS
                       ) -> List[str]:
    """Deduped string terms, first occurrence wins, capped.

    A bare string is not a term list (never split into
    characters); non-string and overlong items drop.
    Exact list/tuple/set only (query-check-c): dict keys are
    not terms and an unbounded iterable never hangs the scan.
    """
    if type(terms) not in (list, tuple, set, frozenset):
        return []
    if type(cap) is not int or cap < 1:
        cap = MAX_QUERY_TERMS
    cap = min(cap, 500)
    out: List[str] = []
    seen = set()
    for item in list(terms)[:MAX_TERM_SCAN]:
        if type(item) is not str:
            continue
        text = item.strip()
        if not text or len(text) > MAX_TERM_LENGTH or text in seen:
            continue
        seen.add(text)
        out.append(text)
        if len(out) >= cap:
            break
    return out
