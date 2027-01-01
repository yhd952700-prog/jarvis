# Crawl4AI audit 2026-12-29

> **SUPERSEDED 2026-12-31** by OSS face 7 in
> `docs/OSS-FACE-REPLACEMENT-20261231.md`: Crawl4AI lost the
> crawl face to Scrapling 0.5.4 (54 deps, own Playwright stack
> = second browser authority, markdown duplicate). The
> crawl4ai-check status entry and `src/common/crawl4ai_status.py`
> are deleted; Crawl4AI is not installed and no code was
> copied. This file is kept as the historical audit record
> only — do not re-add the entry from it.

Object: unclecode/crawl4ai, ~8.9万星 (queue snapshot), async browser
crawler turning pages into clean/fit Markdown and structured JSON.
LICENSE original verified: Apache-2.0 text plus an added Attribution
Requirement (prominent credit in NOTICE/README/About/help for
distributions, publications and public uses) — not plain Apache-2.0.
Design learned only, no code copied, so no attribution obligation
taken on. Static audit of public LICENSE/README text only; not
installed, not run, no real sites/accounts touched, temp files cleaned.

## Three piles
- Already stronger: approval gates/outbound consent, Space isolation,
  SSRF/egress, crawl scope judgement (seed host/depth/budget, Firecrawl
  batch), Trafilatura body extraction with honest fallback, domain-scoped
  secret fill, snapshot ref expiry, cached-action replay judgement, no
  default model. Its magic/anti-detection mode and proxy/session routes
  are Jarvis forbidden zone.
- Missing and worth learning (landed): extraction strategy judgement.
  Deterministic CSS/XPath/regex extraction needs no model; LLM
  extraction sends page content to a model. Landed in sole authority
  `src/common/crawl_value.py` (`judged_extraction_strategy` /
  `extraction_may_run`): deterministic needs a bounded non-empty text
  rule; LLM needs exact True owner opt-in, a bounded non-empty schema
  of text field types, and an explicitly chosen model — no default
  model, garbage never defaults to LLM, deterministic failure never
  silently escalates to a model.
- Not learned: magic anti-bot mode, proxy/cookie session bypass,
  cloud hosted default, LLM content filter by default, whole
  Playwright/Patchright stack as a second browser authority.
- Registered triggers: fit-Markdown filter judgement (pruning/BM25
  query relevance, filtered output never silently empty), numbered
  citation resolution judgement, deep-crawl strategy (BFS/DFS/
  best-first) opt-in judgement on top of existing scope bounds,
  cache-mode freshness judgement — when the real crawl surface wires.

## Mockery payback (no forbidden zone)
1. Their CSS extraction runs model-free; Jarvis had no strategy
   judgement and could have sent pages to a model by default — repaid.
2. Their fit Markdown strips boilerplate with named filters; Jarvis
   body extraction exists but fit-filter judgement does not — owed.
3. ~8.9万星, pip/Docker installable; Jarvis CI red, real backend not
   connected, Windows real machine unverified, formal package absent,
   Release zero — still owed, anti-fan watching.
4. Their licence adds attribution on top of Apache; copying code
   without the credit would be both theft-adjacent and sloppy — design
   only, stance unchanged.

## Verification
Guard red first (ImportError) then green 4 passed; narrow regression
crawl4ai+firecrawl+agent-reach+stagehand 16 passed, `--noconftest`
labelled, final state by CI. Ruff F,E9 clean. Unverified: CI terminal,
full conftest, real crawl/extraction wiring, Windows real machine,
upstream runtime, Hughes visual check.
