# DeepSeek Harness audit (queue 135, 2026-12-29)

Object: deepseek-ai/deepseek-harness (`dsh`), about 302k stars
at audit (queue snapshot 29.8万), TypeScript/Node agent harness,
everything-is-a-plugin on Cordis, Web UI/headless/SDK/ACP
surfaces, developer preview with breaking changes.
Licence: MIT verified in repo LICENSE text (README: MIT,
third-party in THIRD_PARTY_NOTICES.md); direct use allowed with
notice retained. This batch learned design only, copied no code,
installed/ran/cloned nothing, touched no real account. Trade is
just one job Jarvis does, not a singled-out core.

Three piles:
- Already stronger: approval gate/outbound always asks, Space
  isolation, no default model, spend caps, telemetry default
  off, localhost binding, no owner login wall, six cores fixed.
- Missing and worth learning (landed): profile = named
  composition of ordered bundles; patch layers replace whole
  rows by id, later wins; sandbox and approval are independent
  knobs; external plugins execute trusted host code so install
  is code deployment. Landed `plugin_value.
  judged_plugin_composition/plugin_composition_may_boot` sole
  authority, stricter than upstream: composition bound to a
  named Space, base bundle first, registered bundles only,
  patches can never remove approval/sandbox/spend-cap core
  rows, external plugins need owner approval + exact version
  pin + licence checked, danger-full-access never pairs with
  approval-never, garbage reads None and never boots.
- Not learning: whole Cordis runtime as second agent-loop/UI
  authority, no-privileged-core (approval/sandbox replaceable
  by patch), developer-preview breaking API as stable surface,
  npx-latest floating install, telemetry feedback upload
  defaults, brand assets.
- Registered triggers: bundle registry generation, patch diff
  review judgement, plugin unload/reversible-effects proof,
  session-log replay/fork judgement, per-agent tool-scope
  judgement; pending real plugin-runtime wiring.

Verification: guard red ImportError then green 7; narrow
regression deepseek-harness + t3code 12 passed
(--noconftest labelled, terminal state by CI); ruff F,E9
clean; blind draw read-only+never boots, patch removing
spend-cap refused, duplicate bundle refused.
Unverified: CI terminal, full conftest, real plugin runtime,
Windows real machine, upstream runtime, Hughes visual check.

Seven hats self-mockery: owner-double cannot use a judgement
to compose anything today; opponent-author standard is a
302k-star running harness; evidence judge accepts only guard
green; maintainer-in-a-year inherits another judgement brick;
red team notes patch-removes-core is now refused by name;
paying customer pays nothing for this; roadside dog sees no
installable Jarvis. Promise: real backend estimate
2026-12-31 to 2027-01-02 stays on the wall, this batch does
not repay it. Blind draw recorded above.

Mockery (60 methods, every completion, incl. working method):
method 2, theirs boots a plugin tree in one npx command with
real users, Jarvis judgement repays this batch and no real
composition boots for the owner; method 1, about 302k stars
MIT installs and runs, against CI red / real backend not
connected / Windows unverified / no formal package / Release
zero, old four all owed; working method: audit judgements keep
stacking bricks, claim format wrong once and fixed by worker,
ci-watch report still owed; method 23, theirs downloads and
runs, Jarvis download points at air; method 29, agent harness
and booking flights/chatting/trade are the same level, none
truly connected.
