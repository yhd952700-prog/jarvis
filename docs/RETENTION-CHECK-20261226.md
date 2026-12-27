# Retention check 2026-12-26

Baseline integration efa347917. Policy-check-b covered retention
verdict shapes (TS policy/planning verdicts); this batch covers the
remaining Python retention surfaces. New sole shape authority
`src/common/retention_value.py` (generic text/number/bounded-JSON
delegates to `policy_value`; verdict judgement stays TS cores).
Probes first; guard tests `tests/test_retention_check_20261226.py`
red 8 -> green 8.

## True defects fixed
1. Identity reclassification: `register_derivative` overwrote an
   existing original and made it purgeable; `get()` returned the
   live metadata so callers could reclassify an original or clear
   hold ids. Any re-registration of an existing id is refused;
   `get`/register return copies; `created_at` is a judged
   registration parameter instead of alias mutation.
2. Hold guard at the enforcement point: a custom policy could
   purge a derivative carrying metadata legal-hold ids; archive /
   purge backend failures reported fake success. Held derivatives
   block as `blocked_by_hold`; failed cold writes/removals keep
   the record and rewrite the decision.
3. Legal holds: list scope never matched any record (protection
   that silently never existed), negative/NaN/string TTL made an
   already-inactive hold, snapshot/returned holds were live
   aliases that could lift the registry's hold. All judged;
   copies returned; garbage clock keeps the hold; registry capped.
4. Lifecycle/migration: string class/state crashed `to_dict`,
   bare-string hold ids read as characters, `extra` aliased,
   deserialize crashed on garbage envelopes, `migrate` downgraded
   a v99 envelope to v1. Judged/coerced, deep copies, garbage
   raises ValueError, version never downgrades.
5. Archival/capacity/observability: cold put/get key+payload
   shapes, fixed tmp name race, object-storage prefix/record
   traversal segments, bucket/config garbage; capacity negative
   counts / NaN headroom / bare-string warnings read as chars,
   estimate/threshold inputs and verdicts judged before use;
   metrics snapshot cleans garbage counters, audit sink judges
   outcome/principal/details.
6. Data-retention prune shapes: `max_delete=-1` reached SQLite
   as `LIMIT -1` (unlimited), infinite cutoff deleted future
   rows, string cap crashed, directory db path crashed, orphan
   knowledge-hash cleanup ignored the per-round cap, briefs
   verdict index `-1` deleted the last (future) file and `99`
   crashed mid-deletion, settings/plan verdicts were bool()/int()
   coerced. All judged before any deletion; invalid shapes raise
   ValueError and delete nothing.

## Residuals
- Legal-hold registry remains volatile in-process (documented
  latent defect in legal_hold.py; durability is the retention
  owner's wiring decision, not changed here).
- Stored bad rows are not rewritten (deletion needs Hughes
  approval).
- TS-core verdict judgement unchanged; CI terminal is proof for
  full-conftest runs (host load, `--noconftest` labelled).
