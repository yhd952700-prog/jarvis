"""Tag judgement sole authority (tag-check-b 20261227).

Tag lists were judged by a dozen local copies: a fullwidth tag was
a second identity beside the ASCII one, a Cyrillic homoglyph
``admin`` rode in, bidi/pure-punctuation/split-secret tags survived
on most surfaces, and evil str subclass hooks crashed event /
verification / zendesk tag reading.  One tag is one label: the
single-tag judgement delegates to the registry judgement in ``catalog_value``
(NFKC + Zs folding, homoglyph/filler shadow refusal via the
principal shadow fold, secret refusal, exact str only), and list
judgement here bounds the scan, dedupes canonically and keeps
order.  Domain caps/container shapes stay with each caller.
"""
from __future__ import annotations

from itertools import islice
from typing import Any, List, Optional

from src.common.catalog_value import registry_label_or_none

MAX_TAG_SCAN = 10000

_INJECTION = frozenset(";|<>?#,")
_NAMESPACE_STEMS = frozenset({
    "bot", "agent", "space", "human", "user", "owner",
    "company", "system", "role", "principal"})


def tag_or_none(value: Any, high: int = 200) -> Optional[str]:
    # Namespace tags (``bot:<id>`` memory attribution) are
    # canonical tags, not principals (ci38-chat: the principal
    # label judgement dropped them, so cross-bot memory lost
    # its bot attribution); shadow/secret/Windows/encoded and
    # placeholder tags still refuse via the registry judgement.
    tag = registry_label_or_none(
        value, high, allow_namespace=True)
    if tag is None:
        return None
    # tag-check-c: injection separators split one tag into two
    # downstream (list/log/export faces; consent/permission
    # identity faces already refuse this set), and a named
    # HTML entity is a second spelling beside the bare tag.
    if any(ch in _INJECTION for ch in tag):
        return None
    from src.common.grant_value import _named_entity_shadow
    if _named_entity_shadow(tag):
        return None
    # Namespace tags are stem:id -- an empty id, a traversal /
    # slash id or a second colon is not an attribution, it is
    # a second identity hiding behind the canonical stem.
    stem, found, rest = tag.partition(":")
    if found and (not stem or not rest or "/" in rest
                  or "\\" in rest or ".." in rest
                  or (stem.casefold() in _NAMESPACE_STEMS
                      and ":" in rest)):
        return None
    return tag


def tags_or_empty(value: Any, cap: int = 50, chars: int = 200, *,
                  containers=(list, tuple), bare_string: bool = False,
                  scan: int = MAX_TAG_SCAN,
                  dedupe: bool = True,
                  truncate: bool = False) -> List[str]:
    if type(cap) is not int or not 1 <= cap <= 1000:
        return []
    if type(scan) is not int or not 1 <= scan <= 100_000:
        return []
    if type(chars) is not int or not 1 <= chars <= 4096:
        return []
    if type(bare_string) is not bool or type(dedupe) is not bool \
            or type(truncate) is not bool:
        return []
    if bare_string and type(value) is str:
        items = [value]
    elif type(value) in containers:
        items = islice(iter(value), scan)
    else:
        return []
    out: List[str] = []
    seen_raw: dict = {}
    seen_fold: set = set()
    judged_cache: dict = {}
    for item in items:
        # Garbage/duplicate prefixes must not eat the scan cap
        # and hide the real tag (model/knowledge/publish faces
        # already scan 10000 with dedupe; the authority scanned
        # 1000 raw rows, so 1000 junk rows hid alice).  Exact
        # repeats reuse the judged verdict, cheap shapes skip
        # the full judgement.
        if type(item) is str and item in judged_cache:
            tag = judged_cache[item]
        elif type(item) is not str or not item.strip() \
                or len(item) > 4096 \
                or any(ch in _INJECTION for ch in item):
            tag = None
            if type(item) is str and len(item) <= 4096:
                judged_cache[item] = None
        else:
            # Import surfaces cap tag length by truncation, not
            # by dropping the whole tag (memory-sweep2).
            tag = tag_or_none(item, 4096 if truncate else chars)
            if tag and truncate:
                tag = tag[:chars] or None
            judged_cache[item] = tag
        if not tag:
            continue
        # Case-shadow spellings are one tag (Coder/coder/CODER;
        # model/knowledge faces already fold, first wins).
        fold = tag.casefold()
        # ci34: dedupe=False keeps exact duplicates, but a shadow
        # spelling (fullwidth/NBSP/case) of an already-present
        # tag is the same tag, not a second one (tag-check-b/c).
        if not dedupe and fold in seen_raw \
                and item != seen_raw[fold]:
            continue
        if not dedupe or fold not in seen_fold:
            seen_raw.setdefault(fold, item)
            seen_fold.add(fold)
            out.append(tag)
            if len(out) >= cap:
                break
    return out
