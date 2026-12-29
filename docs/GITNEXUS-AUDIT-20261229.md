# GitNexus audit (2026-12-29)

Queue 91. abhigyanpatwari/GitNexus, ~4.9万 stars queue
snapshot, codebase knowledge graph of symbols, calls,
dependencies and execution flows, served through MCP
tools (query / context / impact / detect_changes /
rename / cypher), CLI and a web explorer.

Licence PolyForm Noncommercial 1.0.0, verified in the
repo LICENSE original text (Required Notice: Copyright
Abhigyan Patwari). Restricted, not OSI open source:
noncommercial use only, commercial use needs a licence
through Akon Labs (enterprise SaaS/self-hosted). Learn
design only, no code taken, nothing installed/run, no
real account touched; shallow sparse clone read as text
only and cleaned up. Trade is one job Jarvis does, not
singled out as core.

## Three piles
- Already stronger: approval gate / outbound always asks,
  Space isolation, no default model, spend caps, telemetry
  default off, localhost binding, locked console shape,
  no owner login wall, code-index freshness judgement
  (codebase-memory-mcp batch) and edge-provenance
  judgement (Graphify batch) already in graph_value.
- Missing and worth learning (landed): impact-query
  judgement sole authority in src/common/graph_value.py --
  judged_impact_query/impact_query_may_run. Direction
  named (upstream/downstream/both), depth bounded 1..10,
  an impact answer claims current blast radius only from
  a fresh index; stale or partial index refuses
  (refuse_stale_index) instead of dressing old edges as
  current; garbage reads None and never runs.
- Not learning: PolyForm Noncommercial code in a
  commercial product, whole graph engine as second code
  authority, raw Cypher surface by default, rename apply
  without preview plus approval, analyze writing hooks /
  skills / context files by default, enterprise PR-review
  / auto-reindex / multi-repo graph as hosted dependency.

## Registered triggers
Rename preview-before-apply judgement (preview named,
apply needs owner approval, classes/members refused like
theirs), detect_changes diff-scope judgement, execution
-flow trace depth/budget judgement, graph query result
budget judgement -- pending real code-graph wiring.

## Verification
Guard tests/test_gitnexus_audit_20261229.py red
ImportError then green 4 passed; narrow regression
gitnexus+context7+chainlit 12 passed (--noconftest
labelled, terminal state by CI); ruff F,E9 clean.
Unverified: their runtime/MCP tools, CI terminal, full
conftest, real impact-query wiring, Windows real
machine, Hughes visual check.
