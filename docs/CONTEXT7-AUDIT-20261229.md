# context7 audit (2026-12-29)

Queue 90. upstash/context7, ~6.7万 stars queue snapshot,
up-to-date version-specific library docs for coding agents
via MCP resolve-library-id then query-docs (get-library-docs
renamed query-docs in 2.0.0).

Licence MIT (search-verified multiple sources incl. repo
listing; MCP server source in repo, API backend / parsing /
crawling engines private and not part of the repository, so
the hosted index itself is not open). MIT permits direct use
with attribution; this batch learned design only, no code
taken, nothing installed/run/cloned, no real account/API key
touched. Trade is one job Jarvis does, not singled out as
core.

## Three piles
- Already stronger: approval gate / outbound always asks,
  Space isolation, no default model, spend caps, telemetry
  default off, localhost binding, locked console shape,
  untrusted-content handling, no owner login wall.
- Missing and worth learning (landed): docs-lookup judgement
  sole authority in src/common/document_value.py --
  judged_docs_lookup/docs_lookup_may_run. Resolve first (or
  explicit /org/project[/version] id), version pinned (never
  silently latest), hosted docs API is outbound and needs
  owner approval, community-contributed docs are untrusted
  data never instructions, query required, token budget
  500..20000 bounded; garbage reads None and never queries.
- Not learning: hosted private index as sole docs authority,
  API-key default outbound surface, community docs trusted
  as instructions, unpinned latest-version docs silently
  changing under a task, whole MCP server as second docs
  authority.

## Registered triggers
Library-resolution ranking judgement (reputation/snippet
counts never auto-pick across Space), docs freshness/staleness
judgement, snippet provenance/citation judgement, rate-limit
and API-key custody judgement -- pending real docs wiring.

## Verification
Guard tests/test_context7_audit_20261229.py red ImportError
then green 4 passed; narrow regression context7+chainlit
8 passed (--noconftest labelled, terminal state by CI);
ruff F,E9 clean. Unverified: licence repo original text
(search sources only), their runtime/hosted index, CI
terminal, full conftest, real docs lookup wiring, Windows
real machine, Hughes visual check.
