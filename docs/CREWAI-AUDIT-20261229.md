# CrewAI audit 2026-12-29

Object: crewAIInc/crewAI, ~62k stars, LICENSE verified MIT
(Copyright (c) 2025 crewAI, Inc.) from shallow temp clone, static
only, clone deleted, nothing run. Commercial AMP layer not audited.

## Three piles
- Already stronger: approval gates/human_input is opt-in there,
  default off; Space isolation; long-term memory provenance;
  delegate chain judgement; spend caps per Bot/task.
- Missing, landed: crew process judgement sole authority
  `src/common/crew_value.py` — exact sequential/hierarchical,
  hierarchical without exact manager refused (never silently
  downgraded), garbage/fullwidth/case mode reads None (never
  defaults sequential); guardrail retry cap 3 exact-int only.
- Not learned: role/backstory persona prompt as identity, manager
  LLM free delegation without approval, default OpenAI model/embedder,
  YAML crew config as authority, AMP commercial layer.
- Registered triggers: expected_output required-field gate at task
  creation surface, Flows event/state pattern, task context wiring
  judgement — when those surfaces are wired.

## Mockery points (global authors, point by point)
1. "Hierarchical with no manager? We require one." — landed refusal.
2. "Guardrail retries capped at 3; yours retry forever?" — landed cap.
3. "human_input off by default" — Jarvis approval always-on, stronger.
4. "Role+goal+backstory in a prompt is not identity" — not learned.

Guard: tests/test_crewai_audit_20261229.py red (missing module) ->
4 passed --noconftest labelled. Ruff F,E9 clean.
Unverified: CI terminal, full conftest, Windows, Hughes acceptance.
