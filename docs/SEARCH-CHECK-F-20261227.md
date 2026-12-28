# SEARCH-CHECK-F 2026-12-27

Scope: `src/common/search_value.py` sole-authority residual
exact/secret/unbounded shapes. Search b (session/enterprise/
memory backend), c (working memory/kernel/cross-Bot/merge),
d (knowledge docs/CLI memory), e (gateway merge/pagination,
fulltext isolation, file limit, evil subclass text) judged
surfaces not redone. Probes temp-dir only, all hit first.

True defects fixed:
1. Secret-shaped identity/tag/principal/session/account rode
   through; bidi/ZWSP/CGJ identity split shadow identities.
   Identity judgement now rejects secret shape (delegates
   `session_value.secret_shaped_text`) and Cc/Cf/Zl/Zp/CGJ/VS
   (ZWNJ/ZWJ kept). Owner query text stays searchable;
   Zl/Zp in query rejected.
2. Megabyte padding strip-scanned whole before bound judged;
   raw length judged first. Astronomical `max_len` widened
   the query bound; capped at MAX_SEARCH_QUERY.
3. `search_min_score(10**400)` / `search_epoch(10**400)`
   crashed OverflowError; evil float subclass fabricated
   score. Exact numeric + bit-length guard.
4. Evil list `__iter__` fabricated `["admin"]` known
   principals; exact containers only, secret items drop.
5. `search_text_or_empty` garbage cap crashed, secret/bidi
   display text rode; cap judged, secret/unsafe reads empty.
6. Hit-row secret session_id/role/snippet/account rode to
   frontend; judged identity/display fields, garbage
   session_id drops the row.

Verification: guard `tests/test_search_check_f_20261227.py`
red 4 then green 4. Narrow regression search b/c/e +
index-c + f: 20 passed / 4 failed, the 4 sparse-tree
missing-module failures identical on stash baseline
(`--noconftest`, high load; CI terminal is authority).
search-d guard not collectable in sparse tree (missing root
`error_types.py`, pre-existing). ruff F,E9 clean. Tests zero
deletion. Stock bad rows read-cleaned only, never rewritten
or deleted (Hughes approved deletion needs backup + list +
CI-green round). Unverified: CI terminal, full conftest,
resident old tree, real tantivy, Windows real machine, real
accounts.
