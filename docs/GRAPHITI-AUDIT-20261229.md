# Graphiti audit 2026-12-29

Object: getzep/graphiti, temporal knowledge graph engine behind Zep,
~3.2万星 queue snapshot. LICENSE verbatim verified Apache License
2.0 (January 2004); direct code use permitted with notice retained.
This batch learned design only, no code copied. Static audit of
public material only; not installed, not run, no real account/site
touched; temporary clone cleaned.

## Three piles
- Already stronger: approval gates, Space isolation, memory
  provenance, instinct injection cap with policy=False (memory is
  never a command), evidence-backed observation judgement
  (Hindsight batch), memory write-operation judgement (Mem0 batch).
- Missing and worth learning (landed): bi-temporal fact windows.
  Graphiti facts carry valid time (valid_at/invalid_at, when true
  in the world) and transaction time (created_at/expired_at, when
  learned/retired); contradiction invalidates, never deletes.
  Landed sole authority src/common/memory_temporal_value.py:
  judged_temporal_fact / fact_may_inject_current. Current belief
  requires both clocks to cover the moment; invalidated/superseded
  facts stay historical, never inject as current; garbage stamps
  and inverted/empty windows read None, never current.
- Not learned: default OpenAI extraction/embedding binding, graph
  database (Neo4j/FalkorDB/Neptune) as required substrate, hosted
  Zep commercial layer, LLM-decided invalidation without approval
  judgement, plain search surfacing invalidated edges beside live
  ones (their read path does not enforce the model by default).

## Registered triggers
- Episode-sourced provenance wiring (fact -> source episode ids)
  when memory write path connects.
- Point-in-time recall query surface (as-of moment) in frontend.
- Community/cluster summarisation over fact graph, after real
  memory graph exists; no fake graph now.

## Mockery repayment (world authors, point by point)
1. "Your facts have no validity window; stale reads as current
   forever" -- repaid this batch, both clocks judged.
2. "Invalidate-not-delete is basic; you overwrite and lose
   history" -- judgement landed; storage wiring still owed.
3. "3万星 graph engine runs on real databases; your memory is
   judgement layers, CI red, real backend unconnected, Windows
   unverified, no formal package" -- still owed, honestly.

## Verification
Guard tests/test_graphiti_audit_20261229.py red (module missing)
then green; narrow regression labelled --noconftest; ruff F,E9.
Unverified: CI terminal, full conftest, Windows real machine,
Graphiti runtime, Hughes visual check.
