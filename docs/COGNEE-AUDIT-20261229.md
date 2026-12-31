# Cognee audit 2026-12-29

Object: topoteretes/cognee, HEAD 847de5b (v1.6.21), ~3.4万星 (queue snapshot).
Licence: Apache-2.0 LICENSE text verified verbatim; NOTICE.md:
"topoteretes - cognee, Copyright © 2024 Topoteretes UG. (haftungsbeschränkt), Berlin."
Design learned, no code copied; attribution retained here and in code comment.
Static audit of public README/LICENSE/NOTICE only; never installed/run;
temp clone cleaned. Clone result tripped execution-risk check; text-only after.

## What it is
AI memory platform: documents/code/conversations -> self-hosted knowledge
graph. Four operations remember/recall/improve/forget; session memory
(fast cache) vs permanent graph; improve distils session lessons into
permanent memory; forget scoped item/dataset/all; ontologies; auto-routing
recall; local CPU models without API key; COGX exchange import.

## Three piles
- Already stronger: approval gates, Space isolation, memory provenance,
  instinct injection cap + memory-is-never-a-command, evidence-backed
  observation judgement (Hindsight batch), secret-shaped refusal.
- Missing, landed: memory operation judgement sole authority
  `memory_value.judged_memory_operation/memory_operation_may_run` —
  exact remember/recall/improve/forget, exact session/permanent scope,
  session requires exact session id, permanent forbids one, forget
  requires exactly one exact target (item xor dataset xor all=True);
  garbage/ambiguous never widens to forget-all.
- Not learned: LLM-key-first full pipeline as default, generated answer
  as recall default, whole graph stack adoption, plugin auto-distil
  without approval.
- Registered triggers: ontology-typed entity judgement, session->permanent
  distil promotion gate wired to improve, COGX-style memory exchange
  format, recall strategy routing judgement.

## Mockery repayment (global authors, no forbidden zone)
1. "Four operations is basic, you had no operation authority" — repaid.
2. "forget --all one typo from disaster" — repaid: ambiguity refuses.
3. "3.4万星 graph memory runs, your CI red / backend unconnected /
   Windows unverified / no formal package" — still owed, honestly.

## Verification
Guard red ImportError -> green 4; narrow regression guard+ECC 7 passed
--noconftest labelled; dual-engine memory tests 9 baseline red (sidecar,
unrelated diff: only memory_value append + new test). Ruff F,E9 clean.
Unverified: CI terminal, full conftest, Windows, upstream runtime, Hughes visual.
