"""Search entrance shape sole authority (search-check-b 20261226).

Query-term, offset, vector and provider-search judgement already
live in query_value / pagination / vector_value / research_value.
The residual entrances (conversation search, enterprise knowledge
search, memory backend search) judged nothing: garbage queries
crashed on ``.strip()``, garbage limits crashed ``int()``, a
garbage principal normalised to empty and widened conversation
search to ALL accounts, ``include_expired="false"`` included
expired documents, and one garbage mem0 row crashed the whole
result list.  This module only names the search-entrance shapes;
limit clamping delegates to limit_value, offset to query_value.
Garbage is never str()-ified into a query or an identity, and a
garbage identity never widens scope.
"""
from __future__ import annotations

import math
from typing import Any, List, Optional

from .limit_value import clamped_limit
from .query_value import query_offset

#: Same bound as the file/enterprise search routes (max_length=2000).
MAX_SEARCH_QUERY = 2000
MAX_SEARCH_IDENTITY = 512
MAX_KNOWN_PRINCIPALS = 1000
MAX_SEARCH_TAGS = 100


def _clean_text(value: Any, max_len: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    try:
        text = value.strip()
    except Exception:  # noqa: BLE001 - exploding str subclass
        return None
    if not text or len(text) > max_len:
        return None
    # Surrogates/NUL crash sqlite binding; never a real query/id.
    if any(0xD800 <= ord(ch) <= 0xDFFF or ord(ch) == 0 for ch in text):
        return None
    return text


def search_query_or_none(
        value: Any, *, max_len: int = MAX_SEARCH_QUERY) -> Optional[str]:
    """Real query text or None (garbage/empty/overlong/surrogate)."""
    if isinstance(max_len, bool) or not isinstance(max_len, int) \
            or max_len < 1:
        max_len = MAX_SEARCH_QUERY
    return _clean_text(value, max_len)


def search_identity_or_none(value: Any) -> Optional[str]:
    """Real scope identity (category/project/user/space) or None."""
    return _clean_text(value, MAX_SEARCH_IDENTITY)


def search_limit(value: Any, *, default: int, high: int) -> int:
    """Search page size clamped [1, high]; garbage reads default."""
    if isinstance(value, bool):
        return clamped_limit(None, default=default, low=1, high=high)
    return clamped_limit(value, default=default, low=1, high=high)


def search_offset(value: Any) -> int:
    """Search offset clamped by the query authority; garbage 0."""
    return query_offset(value)


def search_min_score(value: Any) -> float:
    """Finite score floor clamped [0, 1]; garbage/NaN reads 0."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    score = float(value)
    if not math.isfinite(score):
        return 0.0
    return max(0.0, min(1.0, score))


def search_flag(value: Any) -> bool:
    """Only true True includes more (expired/subcategories)."""
    return value is True


def search_abstain(value: Any) -> bool:
    """Relevance gate stays on unless exactly False disables it.

    ``abstain="false"`` is truthy and silently kept the gate in a
    shape no caller meant; garbage must never disable the gate
    either, so only a real ``False`` is the diagnostic escape.
    """
    return value is not False


def known_principals_clean(value: Any) -> List[str]:
    """Known-account list: a bare string is ONE principal.

    Splitting ``"alice"`` per character backfilled conversation
    ownership to accounts ``a``/``l``/``i``/``c``/``e``.  Garbage
    items drop; the list is capped.
    """
    if isinstance(value, str):
        judged = _clean_text(value, MAX_SEARCH_IDENTITY)
        return [judged] if judged else []
    if not isinstance(value, (list, tuple, set, frozenset)):
        return []
    out: List[str] = []
    seen = set()
    for item in value:
        judged = _clean_text(item, MAX_SEARCH_IDENTITY)
        if judged and judged not in seen:
            seen.add(judged)
            out.append(judged)
            if len(out) >= MAX_KNOWN_PRINCIPALS:
                break
    return out


def search_tags_clean(value: Any) -> List[str]:
    """Tag/category list: a bare string is ONE tag, never substring.

    Tampered rows carried bare-string tags (``"secret-tag"``) and
    ``tag in item.tags`` substring-matched, or container items whose
    repr rode into search results.  Only real bounded text items
    survive, capped.
    """
    if isinstance(value, str):
        judged = _clean_text(value, MAX_SEARCH_IDENTITY)
        return [judged] if judged else []
    if not isinstance(value, (list, tuple)):
        return []
    out: List[str] = []
    for item in value:
        judged = _clean_text(item, MAX_SEARCH_IDENTITY)
        if judged:
            out.append(judged)
            if len(out) >= MAX_SEARCH_TAGS:
                break
    return out
