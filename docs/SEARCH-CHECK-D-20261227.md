# SEARCH-CHECK-D 2026-12-27

Residual search entrances (search-check-b conversation/enterprise/
memory-backend and search-check-c working-memory/kernel/cross-bot/
three-store already judged, not redone). Probe first.

## True defects (probe-proven)
1. Knowledge document search: container query reached the
   embedder and echoed back (secret repr), empty query embedded,
   garbage top_k/threshold rode to the store, garbage scope
   crashed AttributeError, abstain="false" read truthy,
   garbage abstention_config unjudged.
2. CLI memory search: container/None query crashed .lower(),
   bool/huge limit rode through, garbage type/category filters
   unjudged, tampered entry rows (container content/category,
   bare-string tags, string importance) crashed the whole
   search and container fields echoed in items.

## Fix (sole authority src/common/search_value.py)
- Added search_abstain (only real False disables the gate).
- documents.search judges query/top_k (search_limit 4/1000)/
  threshold (vector threshold_or_raise, neutral ValueError)/
  abstain/scope/abstention_config at the entrance; garbage
  query/scope fail-closed empty, never widen, never echo,
  embedder untouched.
- CLI search_memory judges query/limit (10/1000)/filters;
  garbage query reads empty; _entry_facts probes only judged
  shapes; items refill only judged fields.

## Verification
- Guards tests/test_search_check_d_20261227.py red 5 -> green 5.
- Regression search-check-b/c + dual-engine memory-cli:
  18 passed, 2 failed pre-existing enum rename drift
  (CliMemoryType vs MemoryType message, add/get surface,
  untouched by this diff). --noconftest high-load label,
  CI terminal is authority.
- Stock bad rows not rewritten/deleted (Hughes approved
  deletion needs backup + list + CI-green round; not done here).
- Unverified: CI terminal, full conftest, resident old tree,
  real embedder/store, Windows, real account.
