# Analytics check 2026-12-27

Scope: `src/common/analytics_query.py` duckdb usage-analytics
input/status/result faces. Presentation already judged by
`usage_value.usage_analytics_view_or_none`; HubSpot analytics
judged by `crm_value`; dashboard analytics TS-judged. Those
were not redone. Probes ran in temp dirs only, with a fake
duckdb module (real duckdb is an optional extra, not installed
on this host; unavailable path stays honest).

## Defects probe-proven and fixed

Judgement sole authority `src/common/analytics_value.py`
(label/space caps delegate to `usage_value`):

1. Container/secret repr inserted: container
   created_at/model/actor/space_id str()-ified into the
   analytics table (and back out in daily rows); container
   space filter and duckdb `__version__` echoed as repr.
   Now exact bounded text, garbage fields clean to empty,
   garbage space filter refuses fail-closed, version exact.
2. Token garbage: `tokens_in=True` counted 1, negative tokens
   subtracted from totals, string tokens coerced, float
   truncated, 1e30 overflowed. Now exact int / integral float
   in [0, MAX_STORED_TOKENS], else 0.
3. Cost garbage: NaN/negative/string cost poisoned sums.
   Now finite [0, 1e12] or unpriced None (cost_complete
   honestly False).
4. Bare-string/dict/None rows crashed with exception text in
   the failure reason; evil `__str__` secret rode reason+log.
   Now exact list/tuple capped at MAX_SUMMARY_EVENTS,
   non-dict rows skipped, reasons/logs carry type name only.
5. Unbounded insert (200k+ rows) and unbounded daily output.
   Now row cap + SQL LIMIT 10001 with result judgement.
6. Tampered engine output trusted raw. Now totals/daily
   judged (counts, money, date/model text, daily cap);
   garbage reads unavailable, never echoes.

## Verification

Guard `tests/test_analytics_check_guard.py` red 6 -> green 7
(`--noconftest`, high load labelled; CI terminal is the
arbiter). Ruff F,E9 clean. Caller `_analytics_view` smoke:
legit and garbage inputs both honest unavailable without
duckdb installed.

Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion; needs backup + list + CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real duckdb extra installed path.
