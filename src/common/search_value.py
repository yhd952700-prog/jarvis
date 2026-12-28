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
import unicodedata
from itertools import islice
from typing import Any, List, Optional

from .limit_value import clamped_limit
from .query_value import query_offset
from .session_value import secret_shaped_text

#: Same bound as the file/enterprise search routes (max_length=2000).
MAX_SEARCH_QUERY = 2000
MAX_SEARCH_IDENTITY = 512
MAX_KNOWN_PRINCIPALS = 1000
MAX_SEARCH_TAGS = 100
MAX_SEARCH_SCAN = 10000
MAX_SEARCH_COUNT = 10 ** 12


def _unsafe(text: str, *, identity: bool) -> bool:
    for ch in text:
        code = ord(ch)
        # Surrogates/NUL crash sqlite binding; never real text.
        if 0xD800 <= code <= 0xDFFF or code == 0:
            return True
        if unicodedata.category(ch) in ("Zl", "Zp"):
            return True
        if identity:
            # Invisible format chars split one visual identity
            # into shadow identities (search-check-f probe);
            # ZWNJ/ZWJ stay legitimate in names.
            if code in (0x200C, 0x200D):
                continue
            if unicodedata.category(ch) in ("Cc", "Cf") \
                    or code == 0x034F or 0xFE00 <= code <= 0xFE0F \
                    or 0xE0100 <= code <= 0xE01EF:
                return True
    return False


def _clean_text(value: Any, max_len: int, *,
                identity: bool = False) -> Optional[str]:
    # Exact str only: an evil subclass strip() returned a secret
    # as the judged query (search-check-e probe).  Raw length
    # first: megabyte padding was strip-scanned whole before the
    # bound was judged (search-check-f probe).
    if type(value) is not str or len(value) > max_len + 1024:
        return None
    text = str.strip(value)
    if not text or len(text) > max_len:
        return None
    if _unsafe(text, identity=identity):
        return None
    # Secret-shaped identities/tags/session ids never ride;
    # the owner's own query text stays searchable.
    if identity and secret_shaped_text(text):
        return None
    return text


def search_query_or_none(
        value: Any, *, max_len: int = MAX_SEARCH_QUERY) -> Optional[str]:
    """Real query text or None (garbage/empty/overlong/surrogate)."""
    if type(max_len) is not int or max_len < 1:
        max_len = MAX_SEARCH_QUERY
    # A garbage astronomical cap never widens the bound.
    max_len = min(max_len, MAX_SEARCH_QUERY)
    return _clean_text(value, max_len)


def search_identity_or_none(value: Any) -> Optional[str]:
    """Real scope identity (category/project/user/space) or None."""
    return _clean_text(value, MAX_SEARCH_IDENTITY, identity=True)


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
    if type(value) not in (int, float):
        return 0.0
    if type(value) is int and value.bit_length() > 64:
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
    if type(value) is str:
        judged = _clean_text(value, MAX_SEARCH_IDENTITY, identity=True)
        return [judged] if judged else []
    # Exact containers only: an evil list __iter__ fabricated
    # ["admin"] as known principals (search-check-f probe).
    if type(value) not in (list, tuple, set, frozenset):
        return []
    out: List[str] = []
    seen = set()
    for item in islice(value, MAX_SEARCH_SCAN):
        judged = _clean_text(item, MAX_SEARCH_IDENTITY, identity=True)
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
    if type(value) is str:
        judged = _clean_text(value, MAX_SEARCH_IDENTITY, identity=True)
        return [judged] if judged else []
    if type(value) not in (list, tuple):
        return []
    out: List[str] = []
    for item in value[:MAX_SEARCH_SCAN]:
        judged = _clean_text(item, MAX_SEARCH_IDENTITY, identity=True)
        if judged:
            out.append(judged)
            if len(out) >= MAX_SEARCH_TAGS:
                break
    return out


def search_count(value: Any) -> int:
    """Store-verdict count: exact non-negative int or 0.

    Garbage totals (list/str/bool/negative) crashed the gateway
    merge int() or inflated totals (search-check-e probe).
    """
    if type(value) is not int or value < 0:
        return 0
    return min(value, MAX_SEARCH_COUNT)


def search_text_or_empty(value: Any, max_len: int = 512) -> str:
    """Exact bounded text or empty (notice/mode refill).

    Display text: secret-shaped or invisible-format text reads
    empty; a garbage cap never crashes or widens the bound.
    """
    if type(max_len) is not int or max_len < 1:
        max_len = 512
    max_len = min(max_len, 100000)
    if type(value) is not str or len(value) > max_len:
        return ""
    if _unsafe(value, identity=True) or secret_shaped_text(value):
        return ""
    return value


def search_epoch(value: Any) -> float:
    """Exact finite epoch seconds in [0, 2100] or 0."""
    if type(value) not in (int, float):
        return 0.0
    if type(value) is int and value.bit_length() > 64:
        return 0.0
    epoch = float(value)
    if not math.isfinite(epoch) or epoch < 0 or epoch > 4102444800:
        return 0.0
    return epoch


def search_hit_row(item: Any, account: Any) -> Optional[dict]:
    """One merged session-search row, judged field by field.

    A tampered store row (container session_id/role/snippet,
    garbage created_at) crashed the merge sort or rode secret
    reprs to the frontend.  Only the store's emitted shape
    survives; a garbage session_id drops the row.
    """
    if type(item) is not dict:
        return None
    session_id = _clean_text(
        item.get("session_id"), MAX_SEARCH_IDENTITY, identity=True)
    if session_id is None:
        return None
    turn = item.get("turn")
    return {
        "session_id": session_id,
        "turn": turn if type(turn) is int and 0 <= turn <= MAX_SEARCH_COUNT else 0,
        "role": search_text_or_empty(item.get("role"), 64),
        "snippet": search_text_or_empty(item.get("snippet"), 2000),
        "created_at": search_epoch(item.get("created_at")),
        "account": _clean_text(
            account, MAX_SEARCH_IDENTITY, identity=True) or "",
    }
