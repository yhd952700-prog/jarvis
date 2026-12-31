# CodeGraph audit 20261229 (queue 138)

Object: colbymchenry/codegraph, ~80k stars (queue snapshot),
local-first code-intelligence CLI + MCP server. Tree-sitter AST
extraction (Rust kernel, ~20 languages) into per-project local
SQLite FTS5, single MCP explore tool by default (narrow tools
unlisted), file-watcher auto-sync. Licence MIT (public sources;
LICENSE text not read verbatim, labelled unverified), usable
with attribution. Design learned only; no code copied, not
installed/run/cloned, no real account touched. Trade is just
one job Jarvis does, not a core.

## Three piles
- Already stronger: approval gate/outbound asks, Space
  isolation, no default model, spend cap, telemetry default
  off, localhost binding, GitNexus impact-query judgement
  (fresh-only), XERJ local-index claim judgement.
- Missing and worth learning (landed): code-graph index
  admission `index_value.judged_code_graph_index/
  code_graph_may_serve` sole authority. Stricter than
  upstream: AST-deterministic only (LLM summary is not code
  truth), local store only, Space-bound, fresh or honestly
  labelled stale while syncing (never silently stale),
  explore-only or allowlisted narrow surface, telemetry off
  unless consented, pinned package install (no curl|shell),
  garbage reads None and never serves.
- Not learning: whole Rust kernel/MCP server as second code
  index authority, curl|sh / irm|iex installers, hosted
  platform, auto-wiring 18 agents' configs, telemetry on.
- Registered triggers: grammar registry pinning, watcher
  debounce/stale-window proof, WAL size budget, dynamic-
  dispatch edge provenance, pending real code-graph wiring.

## Verification
Guard red (collection ImportError) then green 4; narrow
regression codegraph+gitnexus 8 passed (--noconftest labelled,
terminal state by CI); ruff F,E9 clean. Blind draw seed138:
garbage derivation/freshness read None, good graph serves.
Quota full: recycled merged clean chartjs/d3/echarts/easyocr
audit trees (branches kept). Unverified: LICENSE verbatim,
CI terminal, full conftest, real code-graph wiring, Windows
real machine, upstream runtime, Hughes visual check.

## Seven hats / self-mockery / promise
Owner-eyes: judgement is not a code graph Hughes can query.
Opponent author: upstream serves real agents today. Evidence
judge: only guard-green accepted, not wiring. Maintainer in a
year: another judgement brick to keep. Red team: stale graph
labelled fresh is the hole this closes. Paying customer: will
not pay for a judgement. Wild dog: can see nothing installed.
Promise: real wiring rechecked at backend cutover; estimate
2026-12-31 to 2027-01-02 on the wall unchanged, this batch
does not repay it.

## Mockery (60 methods, every completion, incl. working method)
Method 2: theirs pre-indexes real codebases and answers call
paths in one MCP call; Jarvis judgement repaid this batch,
real code graph not wired to Hughes's daily work. Method 1:
~80k stars MIT installs and runs vs CI red / real backend not
connected / Windows unverified / no formal package / Release
zero, old four all owed. Working method: judgement brick
again, quota-full recycling old trees to start, claim format
wrong once self-fixed, ci-watch report still owed. Method 23:
theirs downloads and runs, Jarvis download points at air.
Method 29: code graph level with booking flights, chatting,
trade; none truly wired.
