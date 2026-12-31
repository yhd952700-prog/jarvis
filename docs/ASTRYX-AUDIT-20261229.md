# Astryx audit 2026-12-29 (queue 144)

Object: meta/astryx, ~34k stars (queue snapshot ~3.4万),
Meta design system grown over eight years powering 13,000+
internal apps, now public beta. 150+ accessible components,
brand theming, dark mode, templates and a CLI as one system;
React 19+ peer, StyleX authored but invisible to consumers,
pre-built CSS plus typed React components, no build plugin.
Open internals composed at any level, swizzle ejects a
component's full source into your project to own; theme is
CSS custom property overrides, no fork or wrapper needed;
API, docs and CLI designed so people and AI assistants build
the same way from the same reference. Principles include
guidance over enforcement: pass a value and the component
renders it. Lab package unpublished, charts canary only.

Licence, verified on the repo LICENSE original: MIT,
Copyright (c) 2026 Meta Platforms, Inc. (search result and
LICENSE page read 2026-12-29), usable with attribution
retained. Design learned only, no code copied, not
installed/run/cloned, no real account touched. Trade is
only one job Jarvis does, not a core and not singled out.

## Three piles

Already stronger in Jarvis: approval gate / outbound always
asks, Space isolation, no default model, spend caps
($5/employee/day, $1/task auto-stop), telemetry off,
localhost binding, console shape locked (three zones, menu
names/positions unchanged without Hughes approval), mascot
family as-is, light/dark both checked, chart/whiteboard/
text-diagram/map judgements.

Missing and worth learning (landed):
`render_value.judged_design_system_component /
design_component_may_render`, sole authority. Registered
component only, exact pinned version (beta API churn; no
latest, canary, wildcard or range), theme tokens only,
light and dark both required, accessible label required,
invalid typed props refused instead of rendered blind
(guidance over enforcement refused), swizzle source eject
needs owner approval, console shape never overridden,
agent docs from the same source as human docs. Garbage
reads None, never renders.

Not learning: whole React/StyleX system as second console
or design authority (shape is Hughes's fixed version, one
UI owner), seven stock themes as Jarvis look, templates as
product surface, guidance-over-enforcement rendering,
canary charts or unpublished lab components, CLI writing
guide into AGENTS.md/CLAUDE.md unreviewed, brand assets.

Registered triggers: component registry generation from the
real console inventory, theme token registry, pinned
upgrade diff review with dual screenshots, accessibility
label audit, swizzle ownership record, waiting on real
design-system wiring after backend cutover.

## Seven hats self-mockery

Owner double: Hughes cannot click a judgement; his console
still has no Astryx component in it. Opponent author: Meta
ships 150+ components used by 13,000 apps; Jarvis ships a
verdict about components. Evidence judge: only guard green
accepted, not "design system connected". Maintainer in a
year: ten-name component tuple will rot without a registry
generator. Red team: unpinned beta, shape override and
unapproved swizzle are the holes, all refused by name.
Paying customer: will not pay for a judgement. Wild dog:
can tell nothing is installed.

Promise: real design-system wiring reviewed with the
real-backend cutover, estimate 2026-12-31 to 2027-01-02
hanging on the wall, not a promise; this batch does not
count as repaid. Blind draw seed144: dialog pinned renders,
v-prefixed version refused unpinned, capitalised component
refused unregistered, blank Space refused unnamed.

## Mockery (60 methods, every completion, incl. working method)

Method 2: theirs renders in 13,000 real apps with Storybook
and sandbox today; Jarvis landed a component verdict, not
one component reached Hughes's daily console. Method 1:
~34k stars MIT installable now vs CI red / real backend not
connected / Windows unverified / no formal package / zero
Release, old four all owed. Working method: audit judgement
another brick on the pile, judgement mountain posing as
progress, merge queues behind claims, ci-watch report still
owed, main line dispatch relies on workers checking the
queue. Method 23: theirs npm installs and runs, Jarvis
download clicks air. Method 29: design system same level
as booking flights, chatting, trade -- none truly wired.

Unverified: CI terminal, full conftest, real component
wiring, Windows real machine, their runtime, Hughes check.
