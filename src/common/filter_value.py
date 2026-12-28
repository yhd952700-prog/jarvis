"""Filter judgement: the single authority (filter-sweep 2026-12-26).

Filter predicates were hand-judged per endpoint and disagreed:

* ``bool(value)`` on a filter flag makes the string ``"false"``
  true (shell gate demanded a human arm token for shell="false",
  and ``use_shell`` turned on).
* Enum filters rejected ``""`` / ``" Pending "`` instead of
  reading empty as "no filter" and case/whitespace-normalizing
  to the canonical value, while other endpoints silently
  returned an empty list for the same input.
* Tag/id LIKE patterns were built unescaped, so an id or name
  containing ``%``/``_`` matched (and in the memory derived-copy
  cleanup, deleted) other rows.

All filter normalization goes through here.  Unknown enum values
raise ``ValueError``; callers map that to their existing
400/422 shape.  Empty always means "no filter", never a literal
empty-string match.
"""
from __future__ import annotations

from typing import Any, Iterable, List, Optional, Sequence

from src.common.bool_value import parse_bool_or_none
from src.common.query_text import like_contains_pattern

#: Default cap for a comma/list filter at API boundaries.
MAX_FILTER_ITEMS = 50


def parse_bool_filter(value: Any, default: Optional[bool] = None
                      ) -> Optional[bool]:
    """Boolean filter value, or ``default`` when missing/invalid.

    Accepts real bools, int 0/1, and the usual string spellings
    (case/whitespace-insensitive).  Anything else is invalid and
    yields ``default`` so call sites fail closed by passing
    ``False``.
    """
    # bool-check-b: a garbage default ("false"/container) was
    # returned verbatim and read truthy; only exact bool/None.
    judged_default = default if type(default) is bool else None
    parsed = parse_bool_or_none(value)
    return judged_default if parsed is None else parsed


#: A filter value longer than this is garbage, not a filter.
MAX_FILTER_TEXT_LENGTH = 1024
#: A single list-filter item longer than this drops.
MAX_FILTER_ITEM_LENGTH = 256


def normalize_filter_text(value: Any) -> Optional[str]:
    """Stripped filter text, or None for missing/empty (= no filter).

    Containers/bools and overlong values raise ``ValueError``:
    str()-coercing a list into its repr, or silently reading
    garbage as "no filter", would widen the result set.
    """
    if value is None:
        return None
    # bool-check-b: exact shapes, length first -- an evil int
    # __str__ forged filter text and a huge int crashed the
    # int->str conversion outside the neutral ValueError.
    if type(value) is int:
        if value.bit_length() > 4096:
            raise ValueError("filter value too long")
        text = str(value)
    elif type(value) is str:
        if len(value) > MAX_FILTER_TEXT_LENGTH + 64:
            raise ValueError("filter value too long")
        text = value.strip()
    else:
        raise ValueError("filter value must be text")
    if len(text) > MAX_FILTER_TEXT_LENGTH:
        raise ValueError("filter value too long")
    return text or None


def enum_filter(value: Any, allowed: Sequence[str]) -> Optional[str]:
    """Canonical enum filter value, None for no filter.

    Empty/whitespace reads as no filter; case and surrounding
    whitespace normalize to the allowed spelling.  An unknown
    non-empty value raises ``ValueError`` (never silently
    ignored, which would widen the result set, and never a
    silent empty list the caller cannot distinguish).
    """
    text = normalize_filter_text(value)
    if text is None:
        return None
    # bool-check-b: exact bounded allowed table -- an evil
    # container/candidate casefold forged a canonical value.
    if type(allowed) not in (list, tuple) or len(allowed) > 1000:
        raise ValueError("unknown filter value")
    folded = text.casefold()
    for candidate in allowed:
        if type(candidate) is not str \
                or len(candidate) > MAX_FILTER_TEXT_LENGTH:
            raise ValueError("unknown filter value")
        if candidate.casefold() == folded:
            return candidate
    raise ValueError("unknown filter value")


def split_filter_list(value: Any, *, cap: int = MAX_FILTER_ITEMS
                      ) -> List[str]:
    """Comma/list filter as deduped stripped items, capped.

    Accepts a comma-separated string or an iterable of items;
    empty items drop, first occurrence wins.
    """
    if value is None:
        return []
    # bool-check-b: exact cap/container/items, bounded scan --
    # evil iteration/strip forged items and a huge comma string
    # was split whole before the cap applied.
    if type(cap) is not int or cap < 1:
        cap = MAX_FILTER_ITEMS
    cap = min(cap, 500)
    if type(value) is str:
        raw: Iterable[Any] = _bounded_comma_items(value)
    elif type(value) in (list, tuple, set, frozenset):
        raw = value
    else:
        # dict/bytes/scalars are not item lists; never iterate
        # keys or byte values into filter items.
        return []
    items: List[str] = []
    seen = set()
    scanned = 0
    for item in raw:
        scanned += 1
        if scanned > 10000:
            break
        if type(item) is not str or len(item) > MAX_FILTER_ITEM_LENGTH + 64:
            continue
        text = item.strip()
        if not text or len(text) > MAX_FILTER_ITEM_LENGTH \
                or text in seen:
            continue
        seen.add(text)
        items.append(text)
        if len(items) >= cap:
            break
    return items


def _bounded_comma_items(value: str):
    """Yield comma segments scanning at most ~128k chars."""
    start = 0
    limit = min(len(value), 500 * (MAX_FILTER_ITEM_LENGTH + 1))
    while start <= limit:
        comma = value.find(",", start, limit)
        if comma == -1:
            yield value[start:limit] if start < len(value) else ""
            return
        yield value[start:comma]
        start = comma + 1


def exact_tag_like_pattern(tag: Any) -> str:
    """LIKE pattern matching a JSON-list tag exactly.

    Tags are stored as a JSON array; matching the quoted tag as a
    literal substring (wildcards escaped, use with
    ``ESCAPE '\\'``) cannot match a longer tag that merely
    contains it, and ``%``/``_`` in the tag stay literal.
    """
    if type(tag) is not str:
        raise TypeError("tag must be text")
    if len(tag) > MAX_FILTER_TEXT_LENGTH:
        raise ValueError("tag too long")
    return like_contains_pattern(f'"{tag}"')


def filter_time_window(since: Any, until: Any):
    """Validated (since, until) epoch window, None = unbounded.

    NaN/inf bounds compare false against every row and an inverted
    window matches nothing; both used to read as a silent empty
    list indistinguishable from "no events".  Garbage raises
    ``ValueError``; callers map it to 422.
    """
    import math

    bounds = []
    for value in (since, until):
        if value is None:
            bounds.append(None)
            continue
        if type(value) not in (int, float):
            raise ValueError("time filter must be a number")
        try:
            number = float(value)
        except OverflowError:
            raise ValueError("time filter must be finite") from None
        if not math.isfinite(number):
            raise ValueError("time filter must be finite")
        bounds.append(number)
    if bounds[0] is not None and bounds[1] is not None \
            and bounds[0] > bounds[1]:
        raise ValueError("since must not be after until")
    return bounds[0], bounds[1]
