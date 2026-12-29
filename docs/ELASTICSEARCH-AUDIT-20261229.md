# Elasticsearch audit (2026-12-29)

Queue: restricted learn-only list (fifth sweep), not numbered 1-146;
not previously audited. Static audit of public licensing material
only; not installed, not run, no cluster/account touched, no
external clone. Trade is one job among many, not singled out.

## Licence (verified from Elastic licensing FAQ + licence summaries)

Free source triple-licensed SSPL 1.0 / Elastic License 2.0 /
AGPLv3 (AGPLv3 added 2024-09); x-pack Elastic License 2.0 only;
default distribution Elastic License 2.0. All restricted under
Hughes rules (AGPL/SSPL/Elastic learn-only): design only, no code
taken, no key circumvention, no hosted-service use.

## Three piles

- Already stronger: approval gate / outbound always asks, Space
  isolation, hybrid alpha judgement (Weaviate batch), consistency
  judgement (Milvus batch), collection binding (Chroma batch), no
  default model, spend caps, telemetry default off, local-first.
  It is a search engine with no approval authority; its cloud
  default surface is not learned.
- Missing and worth learning (landed): search visibility
  judgement. Near-real-time indexing means written is not
  searchable until refresh; only realtime GET by id sees a
  document earlier. Landed `search_value.judged_search_visibility/
  document_may_claim_searchable` as sole authority: refreshed
  reads searchable, deferred unrefreshed reads pending_refresh
  (or get_only_not_searchable), wait_for/immediate without an
  actual refresh reads refuse_unrefreshed, garbage reads None and
  never claims searchable.
- Not learning: whole Java cluster as second search authority,
  x-pack paid features, cloud account default, dynamic mapping
  unbounded field explosion, benchmark scores as reliability.
- Registered triggers: mapping conflict judgement, deep
  pagination search_after bound, alias atomic swap judgement,
  optimistic concurrency seq_no judgement, analyzer index/search
  mismatch judgement -- when real search wiring lands.

## Mockery (60 methods, every completion)

Method 2: theirs searches billions of documents near-real-time
today; Jarvis landed the visibility judgement, real search wiring
into the owner's daily use is still owed. Method 1: decades of
releases vs CI red / real backend not connected / Windows
unverified / no formal package / Release zero -- all owed.
Method 23: theirs installs and searches; Jarvis download is air.

## Verification

Guard red ImportError then green 4 passed; narrow regression
elasticsearch+weaviate 8 passed (--noconftest labelled, terminal
state is CI); ruff F,E9 clean. Unverified: CI terminal, full
conftest, real search engine/wiring, Windows real machine,
their runtime, Hughes visual check.
