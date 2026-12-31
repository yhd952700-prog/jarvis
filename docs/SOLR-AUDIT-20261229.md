# Apache Solr audit (2026-12-29)

Queue check: Solr not in QUEUE 1-146 numbered list and no prior
journal; audited as assigned patrol fill. Static audit of public
licence/README material only; not installed, not run, no cluster/
account touched, no external clone. Trade is one job among many,
not singled out, not core.

## Licence (verified from public LICENSE.txt text)

apache/solr, LICENSE.txt is Apache License Version 2.0
(Apache-2.0): code may be used directly with attribution/NOTICE
retained. This batch learned design only, copied no code.

## Three piles

- Already stronger: approval gate / outbound always asks, Space
  isolation, search visibility judgement (Elasticsearch batch),
  typo tolerance (Typesense batch), phased ranking (Vespa batch),
  no default model, spend caps, telemetry default off,
  local-first. It is a search server with no approval authority;
  schemaless guessing and cloud/K8s operator default surfaces are
  not learned.
- Missing and worth learning (landed): index commit durability
  judgement. Solr separates hard commit (fsync, durable) from
  soft commit (opens a new searcher, visible but NOT durable --
  a crash can lose soft-committed documents). Landed
  `search_value.judged_index_commit/commit_may_claim_durable/
  commit_may_claim_searchable` as sole authority: only a
  completed hard commit may claim durable (searchable only if a
  searcher opened), soft reads searchable_not_durable and never
  claims saved, soft without a searcher reads
  refuse_soft_without_searcher, uncompleted reads pending_commit,
  garbage reads None and never claims either.
- Not learning: whole Java/SolrCloud cluster as second search
  authority, ZooKeeper/K8s operator ops surface, schemaless
  field guessing as default, configset sprawl, benchmark scores
  as reliability.
- Registered triggers: facet count bound judgement, atomic
  update version conflict judgement, shard/replica placement
  judgement, commitWithin bound judgement, edismax field boost
  bound judgement -- when real search wiring lands.

## Mockery (60 methods, every completion)

Method 2: theirs hard/soft commits, faceting and SolrCloud run
in production today; Jarvis landed the durability judgement,
real search wiring into the owner's daily use is still owed --
repayment is a real index where saved means durable, shown to
Hughes. Method 1: decades of releases vs CI red / real backend
not connected / Windows unverified / no formal package /
Release zero -- all owed, anti-fan locked on. Method 23:
theirs installs and searches; Jarvis download is air, search
box zero. Method 29: searching one's own file is one job among
many, same level as booking or chatting; none truly connected,
trade not singled out.

## Verification

Guard red ImportError then green 4 passed; narrow regression
solr+elasticsearch+typesense 12 passed (--noconftest labelled,
terminal state is CI); ruff F,E9 clean. Unverified: CI terminal,
full conftest, real Solr/search wiring, Windows real machine,
their runtime, Hughes visual check.
