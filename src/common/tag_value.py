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
from src.common.policy_value import CORNER_BRACKET_PAIR
from src.common.policy_value import GUILLEMET_PAIR
from src.common.policy_value import PARENTHESIS_PAIR
from src.common.policy_value import SQUARE_BRACKET_PAIR
from src.common.policy_value import WHITE_CORNER_BRACKET_PAIR

MAX_TAG_SCAN = 10000

_INJECTION = frozenset(";|<>?#,")
_NAMESPACE_STEMS = frozenset({
    "bot", "agent", "space", "human", "user", "owner",
    "company", "system", "role", "principal"})
# tag-check-d: role-namespace synonyms (principal-check-n) posed
# as attribution tags beside the canonical stems; session: is a
# registry stem, never a canonical tag stem.
_SYNONYM_STEMS = frozenset({
    "subject", "login", "chief", "guest", "viewer",
    "assistant", "session"})
_WRAP_PAIRS = (SQUARE_BRACKET_PAIR, GUILLEMET_PAIR, PARENTHESIS_PAIR,
               CORNER_BRACKET_PAIR, WHITE_CORNER_BRACKET_PAIR, ('"', '"'), ("'", "'"))
_TAIL_VARIANTS = "•·。．"


def _wrapped_or_tail(text: str) -> bool:
    # A whole-token wrapped / tail-variant spelling ([alice],
    # «alice», alice•, alice。) is a second identity beside the
    # bare tag (vault/context faces already refuse it); a
    # phrase tag ([draft] report) is not a wrapped token.
    if not text or any(ch.isspace() for ch in text):
        return False
    if len(text) > 2 and any(
            text.startswith(open_) and text.endswith(close)
            for open_, close in _WRAP_PAIRS):
        return True
    return len(text) > 1 and text[-1] in _TAIL_VARIANTS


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
    if found and stem.casefold() in _SYNONYM_STEMS:
        return None
    if _wrapped_or_tail(tag) or (found and _wrapped_or_tail(rest)):
        return None
    # Non-ASCII namespace separator (label-check-h shape on the
    # tag face): human + CJK + alice posed beside human:alice;
    # allow_namespace skipped the registry-face check, so judge
    # the folded copies here, delegation to the grant authority.
    from src.common.grant_value import _nonascii_separator_copies
    for text in (tag, rest if found else ""):
        for copy in _nonascii_separator_copies(text):
            cstem, cfound, crest = copy.casefold().partition(":")
            if cfound and crest and cstem in (
                    _NAMESPACE_STEMS | _SYNONYM_STEMS):
                return None
    # Labelled PII / synonym-secret value carried by a tag
    # (身份证号-<number>, 取件码-<code>, magic_link-<value>)
    # rode stored/exported tag lists; separator-folded copies
    # delegate to the redaction / joined-secret authorities.
    # A bare topic tag (magic_link, token_count) carries no
    # value and keeps.
    from src.common.redaction import pii_violations
    from src.common.retention_value import _joined_secret
    import re as _re
    _bare_email = _re.fullmatch(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", tag)
    if not _bare_email:
        # Hyphen topic tag (secret-tag) is not a labelled
        # value; colon copy only when tail carries a digit
        # or long value (magic_link-<value>, ci45).
        copies = {tag, tag.replace("-", " ")}
        tail = tag.rsplit("-", 1)[-1]
        if any(ch.isdigit() for ch in tail) or len(tail) >= 12:
            copies.add(tag.replace("-", "："))
        for copy in copies:
            if pii_violations(copy) or _joined_secret(copy):
                return None
    # Leet sensitive spelling (passw0rd/s3cret/t0ken) is not a
    # topic label; judgement delegates to the privacy plaintext
    # field authority, digit/@ marks the leet form.
    from src.common.privacy_value import _is_plaintext_field
    if _is_plaintext_field(tag) and any(
            ch.isdigit() or ch == "@" for ch in tag):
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
    if type(containers) is not tuple \
            or any(type(item) is not type for item in containers):
        return []
    if bare_string and type(value) is str:
        items = [value]
    elif type(value) in containers:
        # Cheap garbage rows must not eat the judged scan budget
        # and hide the real tag (tag-check-d: 20000 injection /
        # blank / None rows hid real); total iteration stays
        # bounded, only judged rows count against scan.
        items = islice(iter(value), 100_000)
    else:
        return []
    out: List[str] = []
    seen_raw: dict = {}
    seen_fold: set = set()
    judged_cache: dict = {}
    judged = 0
    for item in items:
        cheap = type(item) is not str or not item.strip() \
            or len(item) > 4096 \
            or any(ch in _INJECTION for ch in item) \
            or item in judged_cache
        if not cheap:
            judged += 1
            if judged > scan:
                break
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
