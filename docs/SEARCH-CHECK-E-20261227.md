# SEARCH-CHECK-E 2026-12-27

Residual search surfaces (b conversation/enterprise/memory,
c working-memory/kernel/cross-bot/three-store, d knowledge
documents/CLI memory already judged, not redone). Probe first,
temp dirs only.

## True defects (probe-proven)
1. Evil str subclass strip() returned a secret as the judged
   query/identity/tag (search_value _clean_text, index_value
   identity_or_none); garbage principal/tag lists scanned
   unbounded.
2. Gateway session-search merge: garbage store verdict crashed
   int(list), ready/degraded="false" read truthy, container
   notice/mode/row fields rode secret reprs, garbage
   created_at crashed the sort; pagination loop judged
   nothing and fetched unbounded.
3. Fulltext hits with NO scope_id passed the isolation
   recheck (ghost/cross-scope rows entered, count inflated);
   container doc_id str()-ified into results.
4. File search roots/walk crashed on a garbage limit.

## Fix (sole authorities search_value / index_value)
- Exact-str text judgement, bounded scan (10000) for
  principal/tag lists; search_count/search_text_or_empty/
  search_epoch/search_hit_row judge merge verdict refill.
- Merge + pagination loop judge every field, cap fetched
  100000, rows capped 200/page.
- index_value.fulltext_hit_or_none: exact single scope equal
  to the index, exact bounded doc_id, finite score; total
  reconciled minus filtered ghosts.
- File search limit via search_limit (default/high 200).

## Verification
- Guards tests/test_search_check_e_20261227.py red 5 -> green 5.
- Regression search b/c/d/e 20 passed, index-check 6 passed
  (--noconftest high-load label, CI terminal is authority;
  tools-venv lacks regex, fulltext guard mocks query_terms).
- ruff F,E9 clean.
- Stock bad rows not rewritten/deleted (Hughes approved
  deletion needs backup + list + CI-green round; not done).
- Unverified: CI terminal, full conftest, resident old tree,
  real tantivy index, Windows, real account.
