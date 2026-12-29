# Chainlit audit (2026-12-29)

Queue 84. Dispatched object 82 A2UI was already claimed by
another live line (dispatch-guard rc2, yielded); 83 AG-UI
already merged; per brief audited next unaudited 84 Chainlit
(Chainlit/chainlit, ~1.3万 stars queue snapshot, Python chat
UI). First line execution-risk stopped after claim/worktree;
this takeover landed the judgement.

Licence Apache-2.0 (search-verified multiple sources; repo
archived 2026-10-15, community-maintained since 2025-05-01,
last release 2.12.0 2026-08-25, unpatched CVEs reported).
Apache permits direct use with attribution, but archived/
unmaintained status means learn design only in practice; no
code taken, nothing installed/run/cloned, no real account
touched. Trade is one job Jarvis does, not singled out as
core.

## Three piles
- Already stronger: approval gate / outbound always asks,
  Space isolation, no default model, spend caps, telemetry
  default off, localhost binding, locked console shape, no
  owner login wall (Chainlit apps are public by default and
  need auth secret + callbacks; opposite default).
- Missing and worth learning (landed): step-visibility
  judgement sole authority in src/common/step_value.py --
  judged_step_visibility/step_may_show. Tool steps show named
  only when input/output redacted before display and step
  recorded; chain-of-thought never shows raw (Chainlit-style
  cot=full refused, hide_cot_recorded); hidden never means
  not recorded, audit keeps every step; garbage reads None
  and never shows.
- Not learning: whole React chat UI as second console
  authority, public-by-default apps, owner auth-secret login
  wall, Copilot embed script as unapproved outbound surface,
  archived unmaintained dependency as core.

## Registered triggers
Chat-resume judgement (history only with data layer + auth,
resume never crosses Space/user), action-button callback
judgement (click = proposal, never approval bypass), element
attachment admission -- pending real streaming wiring.

## Verification
Guard tests/test_chainlit_audit_20261229.py red ImportError
then green 4 passed (--noconftest labelled, terminal state
by CI). Unverified: licence repo original text (search
sources only), their runtime, CI terminal, full conftest,
real streaming/step wiring, Windows real machine, Hughes
visual check.
