# Cherry Studio audit (2026-12-29)

Queue 80 (Letta 78 already audited 2026-12-26, swapped per
brief), CherryHQ/cherry-studio, ~52k stars (queue snapshot).
Licence Community Edition AGPL-3.0 (public sources): learn
design only, no code taken, Enterprise Edition not touched.
Static audit only: no install, no run, no real account/model.
Trade is one job Jarvis does, not singled out, not core.

## Three piles
- Already stronger: approval gate / outbound always asks, Space
  isolation, no default model preselected, spend caps, telemetry
  default off (theirs anonymous telemetry default on), locked
  console shape, memory provenance.
- Missing, learned, landed: multi-model compare judgement in
  `src/common/model_value.py` sole authority
  (`judged_model_compare`/`model_compare_may_run`/
  `judged_model_compare_results`): every model explicitly
  owner-selected, fan-out bounded at 4, each model carries its
  own provider and spend cap before any call, results labelled
  per model in entry order, a failed model stays failed and is
  never silently substituted, garbage reads None and never runs.
- Not learned: whole Electron desktop as second UI/proxy
  authority, AGPL code, Enterprise central management, 300+
  preset assistant catalogue wholesale (conflicts with Hughes
  creates every Bot himself), telemetry default on, WebDAV/S3
  backup default outbound.
- Registered triggers: provider config import judgement (keys
  only into backend encrypted storage), knowledge-base source
  admission judgement, Mini Apps / unified gateway outbound
  judgement, preset assistant import needs owner confirmation
  judgement -- pending real model wiring.

## Mockery (60 methods, every completion, incl. work style)
Method 2: theirs asks several models side by side today,
install and chat; Jarvis judgement repaid this batch, real
multi-model compare wiring owed.
Method 1: ~52k stars, three-platform installers vs CI red /
real backend not connected / Windows unverified / no formal
package / Release zero -- all owed, anti-fan locked on.
Work style: the first audit line got risk-stopped and handed
over a journal with no judgement landed, main line dispatched
Letta without checking it was audited 2026-12-26 -- 88 audit
journals stacked, real wiring still not through.
Method 23: theirs downloads and runs; Jarvis download is air.
Method 29: multi-model compare is one job among many, trade
same level, none truly connected yet.

## Verification
Guard red ImportError then green 5; narrow regression labelled
--noconftest, terminal state by CI. Unverified: CI terminal,
full conftest, real multi-model compare/provider, Windows real
machine, their runtime, Hughes visual check.
