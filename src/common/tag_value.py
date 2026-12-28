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

MAX_TAG_SCAN = 1000


def tag_or_none(value: Any, high: int = 200) -> Optional[str]:
    # Namespace tags (``bot:<id>`` memory attribution) are
    # canonical tags, not principals (ci38-chat: the principal
    # label judgement dropped them, so cross-bot memory lost
    # its bot attribution); shadow/secret/Windows/encoded and
    # placeholder tags still refuse via the registry judgement.
    return registry_label_or_none(
        value, high, allow_namespace=True)


def tags_or_empty(value: Any, cap: int = 50, chars: int = 200, *,
                  containers=(list, tuple), bare_string: bool = False,
                  scan: int = MAX_TAG_SCAN,
                  dedupe: bool = True,
                  truncate: bool = False) -> List[str]:
    if type(cap) is not int or not 1 <= cap <= 1000:
        return []
    if type(scan) is not int or not 1 <= scan <= 100_000:
        return []
    if bare_string and type(value) is str:
        items = [value]
    elif type(value) in containers:
        items = islice(iter(value), scan)
    else:
        return []
    out: List[str] = []
    seen_raw: dict = {}
    for item in items:
        # Import surfaces cap tag length by truncation, not by
        # dropping the whole tag (memory-sweep2).
        tag = tag_or_none(item, 4096 if truncate else chars)
        if tag and truncate:
            tag = tag[:chars]
        # ci34: dedupe=False keeps exact duplicates, but a shadow
        # spelling (fullwidth/NBSP) of an already-present tag is
        # the same tag, not a second one (tag-check-b).
        if tag and not dedupe and tag in seen_raw \
                and item != seen_raw[tag]:
            continue
        if tag and (not dedupe or tag not in out):
            seen_raw.setdefault(tag, item)
            out.append(tag)
            if len(out) >= cap:
                break
    return out
