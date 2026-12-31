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
from src.common.policy_value import clamped_int
from src.common.policy_value import LINE_PARAGRAPH_SEPARATOR_CATEGORIES

import math
import time
import unicodedata
from itertools import islice
from typing import Any, List, Optional

from .limit_value import clamped_limit
from .query_value import query_offset
from .session_value import secret_shaped_text
from src.common.policy_value import nonneg_int_or_none
from src.common.policy_value import flag_unless_exact_false as _flag_unless_exact_false
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import CONTROL_FORMAT_CATEGORIES
from src.common.policy_value import JOINER_CODEPOINTS
search_abstain = _flag_unless_exact_false  # sole authority: policy_value.flag_unless_exact_false (ci-other-cluster-a21)
search_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

#: Same bound as the file/enterprise search routes (max_length=2000).
MAX_SEARCH_QUERY = 2000
MAX_SEARCH_IDENTITY = 512
MAX_KNOWN_PRINCIPALS = 1000
MAX_SEARCH_TAGS = 100
MAX_SEARCH_SCAN = 10000
MAX_SEARCH_COUNT = 10 ** 12


def _canonical(text: str) -> str:
    # One visual identity, one spelling: NFD/NFC and NBSP /
    # ideographic-space spellings were shadow identities that
    # split scope matching (search-check-g probe).
    folded = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFC", text))
    # Collapse space runs only: str.split() would also swallow
    # Zl/Zp separators the unsafe judgement must reject.
    while "  " in folded:
        folded = folded.replace("  ", " ")
    return folded.strip(" ")


def _has_substance(text: str) -> bool:
    # Pure combining marks / joiners are no identity at all.
    return any(
        not unicodedata.category(ch).startswith("M")
        and unicodedata.category(ch) not in ("Cf", "Zs")
        for ch in text)


def _split_secret(text: str) -> bool:
    # "sk- <token>" split by whitespace dodged the exact
    # secret-shape judgement; the compact spelling is judged.
    compact = "".join(text.split())
    return bool(compact) and secret_shaped_text(compact)


def _unsafe(text: str, *, identity: bool) -> bool:
    for ch in text:
        code = ord(ch)
        # Surrogates/NUL crash sqlite binding; never real text.
        # Noncharacters (U+FDD0-FDEF, U+FFFE/FFFF per plane)
        # are shadow-identity filler, never real text either.
        if 0xD800 <= code <= 0xDFFF or code == 0 \
                or 0xFDD0 <= code <= 0xFDEF \
                or code & 0xFFFE == 0xFFFE:
            return True
        if unicodedata.category(ch) in LINE_PARAGRAPH_SEPARATOR_CATEGORIES:
            return True
        if identity:
            # Invisible format chars split one visual identity
            # into shadow identities (search-check-f probe);
            # ZWNJ/ZWJ stay legitimate in names.
            if code in JOINER_CODEPOINTS:
                continue
            if unicodedata.category(ch) in CONTROL_FORMAT_CATEGORIES \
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
    text = _canonical(str.strip(value))
    if not text or len(text) > max_len:
        return None
    if _unsafe(text, identity=identity) or not _has_substance(text):
        return None
    # Secret-shaped identities/tags/session ids never ride,
    # whitespace-split spellings included; the owner's own
    # query text stays searchable.
    if identity and (secret_shaped_text(text) or _split_secret(text)):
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
    """Search page size clamped [1, high]; garbage reads default.

    Garbage bounds never crash or widen: a garbage default
    crashed int(), an astronomical default/high returned a
    page size past the cap (search-check-g probe).
    """
    if type(high) is not int or high < 1:
        high = 200
    high = min(high, MAX_SEARCH_SCAN)
    if type(default) is not int:
        default = 20
    default = max(1, min(default, high))
    if type(value) is bool:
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
    from src.common.tag_value import tags_or_empty as _judged
    # Search tags are a result list, not an identity set:
    # duplicates in the stored row stay (search-check-f).
    # Raw scan cap on this face: garbage past the cap is
    # not walked to find a late tag (search-check-e).
    if type(value) in (list, tuple):
        value = value[:MAX_SEARCH_SCAN]
    return _judged(value, cap=MAX_SEARCH_TAGS,
                   chars=MAX_SEARCH_IDENTITY, bare_string=True,
                   scan=MAX_SEARCH_SCAN, dedupe=False)


def search_count(value: Any) -> int:
    """Store-verdict count: exact non-negative int or 0.

    Garbage totals (list/str/bool/negative) crashed the gateway
    merge int() or inflated totals (search-check-e probe).
    """
    return clamped_int(value, 0, 0, MAX_SEARCH_COUNT)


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
    text = unicodedata.normalize("NFC", value)
    if _unsafe(text, identity=True) or not _has_substance(text) \
            or secret_shaped_text(text) or _split_secret(text):
        return ""
    return text


def search_epoch(value: Any) -> float:
    """Exact finite past epoch seconds or 0.

    A future created_at pinned a tampered row forever-fresh
    at the top of merged results (search-check-g probe);
    300s of clock skew stays legitimate.
    """
    if type(value) not in (int, float):
        return 0.0
    if type(value) is int and value.bit_length() > 64:
        return 0.0
    epoch = float(value)
    if not math.isfinite(epoch) or epoch < 0 \
            or epoch > time.time() + 300:
        return 0.0
    return epoch + 0.0


def search_hit_row(item: Any, account: Any) -> Optional[dict]:
    """One merged session-search row, judged field by field.

    A tampered store row (container session_id/role/snippet,
    garbage created_at) crashed the merge sort or rode secret
    reprs to the frontend.  Only the store's emitted shape
    survives; a garbage session_id drops the row.
    """
    if type(item) is not dict:
        return None
    # Exact str keys first: an evil str-subclass key ran its
    # hash/eq hooks on lookup and crashed the merge.
    item = {k: v for k, v in item.items() if type(k) is str}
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


# Vespa audit (20261229, Apache-2.0 design): ranking runs in
# phases -- a cheap first phase over every match, a costly
# rerank over a bounded top set, then a global phase over the
# merged best.  Jarvis had hybrid fusion judgement but no phase
# authority: an unbounded rerank_count runs the expensive model
# over the whole corpus, and a rerank/global count larger than
# the phase before it scores hits that phase never produced.
# Counts are exact ints; garbage never guesses a plan, and the
# Space filter is mandatory in every phase.
MAX_RERANK_COUNT = 1000


_phase_count = nonneg_int_or_none


def judged_phased_ranking(*, candidates: Any, rerank_count: Any,
                          global_count: Any,
                          space_id: Any) -> Optional[str]:
    counts = [_phase_count(v) for v in
              (candidates, rerank_count, global_count)]
    if any(c is None for c in counts):
        return None
    total, rerank, global_hits = counts
    if not type(space_id) is str or not space_id:
        return "refuse_no_space"
    if total == 0:
        return "refuse_no_candidates"
    if rerank == 0 and global_hits == 0:
        return "first_phase_only"
    if rerank > total:
        return "refuse_rerank_exceeds"
    if rerank > MAX_RERANK_COUNT:
        return "refuse_rerank_unbounded"
    if global_hits > rerank:
        return "refuse_global_exceeds"
    return "phased"


def phased_ranking_may_run(**kwargs: Any) -> bool:
    return judged_phased_ranking(**kwargs) in (
        "phased", "first_phase_only")


# Typesense audit (20261229, GPL-3.0 design learned, no code taken):
# typo tolerance is its headline, but unbounded typos are noise --
# one edit on a 3-letter token is a different word, and a 1-char
# prefix matches half the index. Jarvis had no typo judgement, so a
# fuzzy search could silently widen. Allowance scales with token
# length, num_typos is capped at 2, prefix applies to the last
# token only (search-as-you-type), and the Space filter must stay
# pinned exactly (Qdrant batch) or the search never runs.


MAX_TYPO_TOKENS = 16
MAX_TYPO_TOKEN_LEN = 64
MAX_NUM_TYPOS = 2


def judged_typo_tolerance(tokens: Any, *, num_typos: Any,
                          prefix_last: Any = False,
                          space_filter_pinned: Any) -> Optional[dict]:
    if space_filter_pinned is not True:
        return None
    if type(num_typos) is not int or not 0 <= num_typos <= MAX_NUM_TYPOS:
        return None
    if type(prefix_last) is not bool:
        return None
    if type(tokens) is not list or not 1 <= len(tokens) <= MAX_TYPO_TOKENS:
        return None
    cleaned = []
    for token in tokens:
        if type(token) is not str:
            return None
        token = token.strip()
        if not 1 <= len(token) <= MAX_TYPO_TOKEN_LEN:
            return None
        cleaned.append(token)
    if prefix_last and len(cleaned[-1]) < 2:
        return None
    allowances = []
    for token in cleaned:
        if len(token) <= 3:
            allowances.append(0)
        elif len(token) <= 7:
            allowances.append(min(num_typos, 1))
        else:
            allowances.append(num_typos)
    if num_typos > 0 and not any(allowances):
        return None
    return {"tokens": cleaned, "num_typos": num_typos,
            "allowances": allowances, "prefix_last": prefix_last}


def typo_search_may_run(tokens: Any, **kwargs: Any) -> bool:
    return judged_typo_tolerance(tokens, **kwargs) is not None


# Elasticsearch audit (20261229, SSPL/Elastic-2.0/AGPLv3 triple
# licence, x-pack Elastic-2.0 only -- restricted, design only, no
# code taken): near-real-time search means a written document is
# NOT searchable until a refresh makes it visible; only realtime
# GET by id sees it earlier.  Claiming "indexed and searchable"
# on write acknowledgement alone lies to the owner, and a write
# that asked wait_for/immediate refresh but never refreshed must
# never read as searchable.  Garbage refresh modes read None.


_REFRESH_MODES = ("wait_for", "immediate", "deferred")


def judged_search_visibility(refresh: Any, *, refreshed: Any,
                             realtime_get: Any) -> Optional[str]:
    if type(refresh) is not str or refresh not in _REFRESH_MODES:
        return None
    if not type(refreshed) is bool \
            or not type(realtime_get) is bool:
        return None
    if refreshed:
        return "searchable"
    if refresh in ("wait_for", "immediate"):
        return "refuse_unrefreshed"
    if realtime_get:
        return "get_only_not_searchable"
    return "pending_refresh"


def document_may_claim_searchable(refresh: Any, **kwargs: Any) -> bool:
    return judged_search_visibility(refresh, **kwargs) == "searchable"


# OpenSearch audit (20261229, Apache-2.0 design): deep paging is
# point-in-time + search_after, never a widened result window.
# from+size past max_result_window (10000) makes every shard
# collect and sort the whole window, scroll pins segments and is
# deprecated, and offset paging over a live index duplicates or
# skips hits as documents land. Jarvis had limit/offset cleaning
# but no deep-paging authority. Shallow pages stay in the window;
# deep pages need a PIT with bounded keep-alive and a unique sort
# tiebreaker; the Space filter must stay pinned exactly.
MAX_RESULT_WINDOW = 10000
MAX_PAGE_SIZE = 1000
MAX_PIT_KEEP_ALIVE_SECONDS = 86400


def judged_deep_paging(*, from_offset: Any, page_size: Any,
                       pit_id: Any, pit_keep_alive_seconds: Any,
                       sort_has_unique_tiebreaker: Any,
                       use_scroll: Any,
                       space_filter_pinned: Any) -> Optional[str]:
    if type(from_offset) is not int or from_offset < 0:
        return None
    if type(page_size) is not int or not 1 <= page_size <= MAX_PAGE_SIZE:
        return None
    if type(use_scroll) is not bool:
        return None
    if type(sort_has_unique_tiebreaker) is not bool:
        return None
    if pit_id is not None and not type(pit_id) is str:
        return None
    if space_filter_pinned is not True:
        return "refuse_no_space"
    if use_scroll:
        return "refuse_scroll_deprecated"
    if from_offset + page_size <= MAX_RESULT_WINDOW:
        return "window"
    if not pit_id:
        return "refuse_deep_window"
    if type(pit_keep_alive_seconds) is not int:
        return None
    if not 1 <= pit_keep_alive_seconds <= MAX_PIT_KEEP_ALIVE_SECONDS:
        return "refuse_pit_keep_alive"
    if not sort_has_unique_tiebreaker:
        return "refuse_no_tiebreaker"
    return "pit_search_after"


def deep_paging_may_run(**kwargs: Any) -> bool:
    return judged_deep_paging(**kwargs) in ("window", "pit_search_after")


# Meilisearch audit (20261229, MIT core design; EE BUSL-1.1 files
# not taken): typo tolerance is on by default but budgeted by word
# length -- one typo from five characters, two from nine, never
# more -- and exact matches rank above corrected ones. Short words
# never expand (one typo matches half the dictionary), disabled
# terms never expand, and digit-bearing terms (model numbers,
# SKUs) never expand unless explicitly allowed: a typo there is a
# different product, not a correction. Garbage reads None.


MAX_TYPO_TERM = 64
TYPO_ONE_MIN_LEN = 5
TYPO_TWO_MIN_LEN = 9


def judged_typo_expansion(term: Any, *,
                          typo_tolerance_enabled: Any,
                          disabled_terms: Any = (),
                          numeric_terms_allowed: Any = False
                          ) -> Optional[dict]:
    if not type(term) is str or not term \
            or len(term) > MAX_TYPO_TERM \
            or term != term.strip() \
            or any(ch.isspace() or ord(ch) < 0x20 for ch in term):
        return None
    if typo_tolerance_enabled is not True \
            and typo_tolerance_enabled is not False:
        return None
    if numeric_terms_allowed is not True \
            and numeric_terms_allowed is not False:
        return None
    if isinstance(disabled_terms, (str, bytes)) \
            or type(disabled_terms) not in (list, tuple, set, frozenset) \
            or any(not type(item) is str
                   for item in disabled_terms):
        return None
    max_typos = 0
    if typo_tolerance_enabled and term not in disabled_terms:
        if not any(ch.isdigit() for ch in term) \
                or numeric_terms_allowed:
            if len(term) >= TYPO_TWO_MIN_LEN:
                max_typos = 2
            elif len(term) >= TYPO_ONE_MIN_LEN:
                max_typos = 1
    return {"term": term, "max_typos": max_typos,
            "exact_first": True}


def typo_expansion_may_run(term: Any, **kwargs: Any) -> bool:
    return judged_typo_expansion(term, **kwargs) is not None


# Apache Solr audit (20261229, Apache-2.0, design learned, no
# code taken): Solr separates hard commit (fsync, durable) from
# soft commit (opens a new searcher, visible but NOT durable --
# a crash can lose soft-committed documents).  Jarvis had search
# visibility judgement (Elasticsearch batch) but no durability
# authority: claiming "saved" on a soft commit lies to the owner.
# Only a completed hard commit may claim durable; soft may claim
# searchable only, and a soft commit that opened no searcher did
# nothing.  Garbage modes/flags read None, never a claim.


_COMMIT_MODES = ("hard", "soft", "none")


def judged_index_commit(mode: Any, *, completed: Any,
                        searcher_opened: Any) -> Optional[str]:
    if type(mode) is not str or mode not in _COMMIT_MODES:
        return None
    if not type(completed) is bool \
            or not type(searcher_opened) is bool:
        return None
    if mode == "none":
        return None if completed else "uncommitted"
    if not completed:
        return "pending_commit"
    if mode == "soft":
        if not searcher_opened:
            return "refuse_soft_without_searcher"
        return "searchable_not_durable"
    if searcher_opened:
        return "durable_searchable"
    return "durable_not_searchable"


def commit_may_claim_durable(mode: Any, **kwargs: Any) -> bool:
    return judged_index_commit(mode, **kwargs) in (
        "durable_searchable", "durable_not_searchable")


def commit_may_claim_searchable(mode: Any, **kwargs: Any) -> bool:
    return judged_index_commit(mode, **kwargs) in (
        "durable_searchable", "searchable_not_durable")


# Lucene audit (20261229, Apache-2.0 design): analysis is a
# contract between indexing and querying -- terms only match if
# both sides tokenize the same way. Indexing Chinese text with a
# CJK/smartcn analyzer and querying with standard (or the
# reverse) silently returns nothing, and keyword-indexed exact
# ids queried as analyzed text miss too. Jarvis had search
# cleaning but no analyzer-pair authority. Matched pairs search;
# only known intentional asymmetries (edge-ngram at index time
# for prefix search, synonym expansion at query time) may run,
# and only when declared verbatim for that exact pair. The
# Space filter must stay pinned exactly; garbage reads None.


_KNOWN_ASYMMETRIES = ("edge_ngram->standard", "standard->synonym")


def _analyzer_name(value: Any) -> Optional[str]:
    if not type(value) is str or not value \
            or len(value) > 32 or value != value.strip() \
            or value != value.lower() \
            or any(not (ch.islower() or ch.isdigit() or ch == "_")
                   for ch in value):
        return None
    return value


def judged_analyzer_pair(*, index_analyzer: Any,
                         query_analyzer: Any,
                         declared_asymmetry: Any = None,
                         space_filter_pinned: Any) -> Optional[str]:
    index_name = _analyzer_name(index_analyzer)
    query_name = _analyzer_name(query_analyzer)
    if index_name is None or query_name is None:
        return None
    if declared_asymmetry is not None \
            and not type(declared_asymmetry) is str:
        return None
    if space_filter_pinned is not True:
        return "refuse_no_space"
    if index_name == query_name:
        return "matched"
    pair = f"{index_name}->{query_name}"
    if declared_asymmetry == pair and pair in _KNOWN_ASYMMETRIES:
        return "declared_asymmetry"
    return "refuse_analyzer_mismatch"


def analyzer_pair_may_search(**kwargs: Any) -> bool:
    return judged_analyzer_pair(**kwargs) in (
        "matched", "declared_asymmetry")
