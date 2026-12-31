# Third-party notices — Rakazo design ports (F line)

This package contains a design / contract port (behaviour
re-implemented for Jarvis from the F-line preparation documents; no
upstream code copied verbatim, no upstream code executed, upstream
source not checked out beyond root-level plain-text license reading)
of:

- Project: Rakazo (elie222/rakazo)
- Upstream paths registered in preparation docs:
  apps/web/src/pages/Shell.tsx, shell/chat/chat-column.tsx,
  pages/shell/resizable-side-panel.tsx (layout_ratios.py)
- License: Apache License, Version 2.0. Redistribution must include
  the full Apache-2.0 license text, retain copyright/attribution
  notices, retain the upstream NOTICE attribution below, and mark
  changed files as modified (Apache-2.0 section 4). The full license
  text is bundled verbatim as LICENSE.txt and the upstream NOTICE
  verbatim as NOTICE.txt in this package (md5-verified copies).
- Trademark: Apache-2.0 grants no trademark rights. The Rakazo name
  is used only for source attribution, not as a Jarvis brand; no
  Rakazo logo, wordmark, mascot shape, or brand font is used.

## Upstream NOTICE attribution (retained)

Rakazo includes third-party code under the notices in its root
NOTICE file, including: importing a Grok Bot
(packages/core/src/agent-import/grok-bot.ts) adapts OpenMausBot's
shared/grok-import.ts, Copyright 2026 Milind Soni and OpenMausBot
contributors, used under the Apache License, Version 2.0; that code
in turn adapts the agent-importers plugin in
hermes-official-plugins, Copyright (c) 2026 Nous Research, used
under the MIT License. None of that third-party code is included in
this package; the attribution is retained here per Apache-2.0
section 4(d) so it travels with any future redistribution.

## Modification record

- layout_ratios.py: three-zone ratio rules (roster 316 default,
  256-480 draggable, 72 collapsed; right panel 384 default; chat
  320 hard floor; panel overlays before chat is squeezed; roster
  collapses next; mobile overlay drawer) re-implemented as pure
  Python presentation arithmetic for the Jarvis workbench contract.
  No employee/session state, no events, no workbench/Runtime wiring.
  Flag JARVIS_RAKAZO_LAYOUT_ENABLED, default OFF.
- Dependencies introduced: none (Python standard library only).
- Vendored / third_party components introduced: none.

## Code-level true port (feature/f-true-port, 2026-12-16)

- email_typo.py: code-level rewrite (TypeScript -> Python) of
  packages/core/src/account/email-typo.ts @ 1cf4ae3, read as plain
  text only (not checked out, not executed, not imported). The source
  file carries no copyright header; packages/core/package.json
  declares Apache-2.0 and the root NOTICE does not mention this file.
  Known-domain list, .com-typo set, edit-distance algorithm, and
  guard rules carried over item by item; modified files are marked as
  modified in the module docstring (Apache-2.0 section 4(b)).
  Flag JARVIS_RAKAZO_EMAIL_TYPO_ENABLED, originally default OFF;
  wired default-ON by feature/rakazo-wire (see below).
- LICENSE.txt / NOTICE.txt: verbatim copies of the upstream root
  LICENSE / NOTICE (true copies, license text only).

## Code-level true port batch 2 (feature/f-true2-port, 2026-12-16)

- organization_domains.py: code-level rewrite (TypeScript -> Python)
  of packages/core/src/account/organization-domains.ts @ 1cf4ae3, read
  as plain text only (not checked out, not executed, not imported).
  The source file carries no copyright header; packages/core/
  package.json declares Apache-2.0 and the root NOTICE does not
  mention this file. Its one imported constant MESSAGING_EMAIL_SUFFIX
  ("@messaging.invalid") was read the same way from
  packages/core/src/account/signup-policy.ts line 20. Domain regex,
  length caps, messaging-domain exclusion, and whole-domain match
  rule carried over item by item; modified files are marked as
  modified in the module docstring (Apache-2.0 section 4(b)).
  Flag JARVIS_RAKAZO_ORGANIZATION_DOMAINS_ENABLED, originally
  default OFF; wired default-ON by feature/rakazo-wire (below).
- LICENSE.txt / NOTICE.txt: verbatim copies of the upstream root
  LICENSE / NOTICE (true copies, license text only; md5 re-verified
  against upstream this batch).

## Wiring batch (feature/rakazo-wire)

- email_typo.py + organization_domains.py are now called from real
  backend paths: POST /v1/companies/{company_id}/member-email/check
  and POST /v1/companies/{company_id}/allowed-domains/validate
  (src/gateway/company_space_api.py) through the service layer
  src/company_space/email_policy.py. Both flags default ON with
  explicit opt-out (=0/false/no/off); calls are advisory and
  fail-open (typo = suggestion only, mismatch reported not
  enforced, disabled/broken port never blocks the main flow).
- layout_ratios.py is unchanged: flag JARVIS_RAKAZO_LAYOUT_ENABLED
  default OFF, not wired into the workbench UI.
- No new upstream code, dependencies, or vendored components;
  LICENSE.txt / NOTICE.txt unchanged verbatim copies.

## Layout wiring (feature/five-rakazo-layout-audit; supersedes above)

- layout_ratios.py is now called from a real backend path:
  GET /v1/workbench/layout-config (src/gateway/workbench.py),
  read-only layout config/resolution. Flag
  JARVIS_RAKAZO_LAYOUT_ENABLED still defaults OFF; flag off the
  endpoint returns enabled=false with null config/layout and the
  current layout behaviour is untouched. The ui2-workbench
  frontend is not modified by this wiring.
- No new upstream code, dependencies, or vendored components;
  LICENSE.txt / NOTICE.txt unchanged verbatim copies.

## Core fusion (2026-12-19)
- layout_ratios.py: flag JARVIS_RAKAZO_LAYOUT_ENABLED default ON
  (explicit off/garbage disables) after safety review: read-only
  pure arithmetic behind account auth, bounded inputs, no state.
  Frontend does not consume it yet (F-line governance in flight),
  so default ON makes the backend contract live, not a UI change.

## Core fusion batch 2 (2026-12-19)
- message_pages.py: code-level rewrite of
  apps/api/src/threads/thread-message-pages.ts @ 1cf4ae3
  (loadMessagePage cursor/around, ThreadMessagePage format),
  wired into GET /v1/chat/history + frontend loadHistory.
- computer_status.py: code-level rewrite of
  apps/api/src/computers/computer-status.ts @ 1cf4ae3
  (toComputerStatus), wired into
  GET /v1/desktop-control/bots/{id}/computer + frontend panel.
- layout_ratios frontend now consumes GET layout-config.
- No new dependencies; LICENSE.txt / NOTICE.txt unchanged.

## Backend-five batch 3 (2026-12-19)
- src/computer/lease.py: model borrowed from
  packages/adapters/src/computers/{computer-execution-lease,
  computer-lifecycle,computer-recovery,computer-idle,computer-wake,
  computer-replacement,bot-computer-switch}.ts @ 1cf4ae3,
  re-implemented in Python (no upstream code copied); modified files
  are marked in the module docstring (Apache-2.0 section 4(b)).
  Jarvis Space isolation + per-Space desktop default-off layered on
  top; SQLite registry; no cloud/cua enablement. (Superseded in
  part by the dual-engine sidecar below: transition decisions
  moved to the TS engine, Python copy deleted.)
  LICENSE.txt / NOTICE.txt unchanged verbatim copies.

## Backend-five batch 3 shard E: dual-engine Node sidecar (2026-12-19)
- sidecar/src/{computer-lifecycle,computer-recovery,computer-lease,
  computer-idle,screen-lease}.ts (converged into the single top-level
  sidecar, shard E 2026-12-19; formerly src/computer/sidecar/src/rakazo/): source
  port of packages/adapters/src/computers/{computer-lifecycle,
  computer-recovery,computer-execution-lease,computer-idle,
  computer-wake,computer-replacement}.ts,
  packages/core/src/computers/computer-state.ts and
  packages/core/src/node/screen-lease.ts @ 1cf4ae3, running in a
  zero-dependency Node >=24 sidecar (Apache-2.0; modified files marked
  in their headers, section 4(b)). Decision cores verbatim;
  Prisma/provider orchestration injected or persisted by the Python
  ComputerLeaseRegistry (single state truth, sidecar stateless).
  LICENSE.txt / NOTICE.txt unchanged verbatim copies.

## Backend five-fusion batch 4: sidecar convergence (2026-12-19)
- The shard-E stdio sidecar above was converged into the single
  dual-engine sidecar: Rakazo cores now at sidecar/src/computer-lease.ts,
  computer-recovery.ts, computer-idle.ts (HMAC loopback IPC,
  src.dual_engine.supervisor); src/computer/sidecar and
  sidecar_client.py deleted with their duplicate copies.

## Dual-engine sixth batch A: account email core (2026-12-19)
- sidecar/src/account-email.ts: true TS port of
  packages/core/src/account/email-typo.ts +
  organization-domains.ts + signup-policy.ts
  MESSAGING_EMAIL_SUFFIX @ 1cf4ae3349e602973d8212eb30edb941a26698b3
  (Apache-2.0; packages/core/package.json declares Apache-2.0,
  root LICENSE/NOTICE; no enterprise/ee paths in
  packages/core/src/account). IPC account.email with Space
  envelope guard; member-email/allowed-domain check aggregation
  moved from Python email_policy.py into this core.
- email_typo.py + organization_domains.py + email_policy.py:
  Python judgement deleted, now flag/adapter/honest-unknown shape
  over src/dual_engine/account_email.py; core unavailable reports
  checked=False/matches=None, never a fabricated verdict.
  Advisory only, never blocks company/member flows.
- LICENSE.txt / NOTICE.txt unchanged verbatim copies.

## Dual-engine seventh batch A: member policy core (2026-12-19)
- sidecar/src/member-policy.ts: form port of
  packages/core/src/account/organizations.ts
  canManageOrganizationMembers/canDeleteOrganization
  @ 1cf4ae3349e602973d8212eb30edb941a26698b3 (Apache-2.0;
  packages/core/package.json declares Apache-2.0, root
  LICENSE/NOTICE; no enterprise/ee paths in
  packages/core/src/account). IPC member.policy with Space
  envelope guard; JARVIS P1 member-management rules moved from
  Python member_policy.py into this core.
- member_policy.py: Python judgement deleted, now adapter over
  src/dual_engine/member_policy.py; core unavailable fails
  closed 503, never a fabricated allow.
- LICENSE.txt / NOTICE.txt unchanged verbatim copies.

## Dual-engine eighth batch A: message pages core (2026-12-19)
- sidecar/src/message-pages.ts: port of
  apps/api/src/threads/thread-message-pages.ts loadMessagePage
  @ 1cf4ae3349e602973d8212eb30edb941a26698b3 (Apache-2.0;
  apps/api/package.json declares Apache-2.0, root
  LICENSE/NOTICE; no enterprise/ee paths in
  apps/api/src/threads). IPC message.pages with Space envelope
  guard (unbound principal-isolated history caller travels under
  global_legacy, payload cross-space claim refused); row content
  never crosses IPC (skeleton judged, Python fills text blocks).
- message_pages.py: Python judgement deleted, now adapter over
  src/dual_engine/message_pages.py; core unavailable fails
  closed, never a fabricated empty page.
- LICENSE.txt / NOTICE.txt unchanged verbatim copies.

## Dual-engine twelfth batch A: natural schedule core (2026-12-19)
- sidecar/src/natural-schedule.ts: schedule judgement form after
  packages/core/src/routines/schedule.ts
  @ 1cf4ae3349e602973d8212eb30edb941a26698b3 (Apache-2.0;
  packages/core/package.json declares Apache-2.0, root
  LICENSE/NOTICE; no enterprise/ee paths in
  packages/core/src/routines). IPC routines.natural with Space
  envelope guard (create passes validated space_id, update passes
  the routine's current space_id, unbound staged/service calls
  travel under global_legacy, payload cross-space claim refused);
  preset cron construction reuses routines-schedule.ts
  cronFromPreset, bilingual grammar/descriptions/hints preserved.
- src/tasks/natural_schedule.py: Python judgement deleted
  (including the _fields_cron bypass), now adapter over
  src/dual_engine/natural_schedule.py; unrecognised text keeps
  ValueError 422, core unavailable fails closed 503, never a
  fabricated cron.
- LICENSE.txt / NOTICE.txt unchanged verbatim copies.

## Dual-engine thirteenth batch A: reminder time core (2026-12-19)
- sidecar/src/reminder-time.ts: schedule judgement form after
  packages/core/src/routines/schedule.ts
  @ 1cf4ae3349e602973d8212eb30edb941a26698b3 (Apache-2.0; root
  package.json declares Apache-2.0, root LICENSE/NOTICE; no
  enterprise/ee paths). IPC reminders.parse with Space envelope
  guard (create passes validated space_id, update passes the
  reminder's current space_id, unbound calls travel under
  global_legacy, payload cross-space claim refused); wall-clock
  conversion reuses routines-schedule.ts
  wallTime/instantOfWallTime (DST gap resolves to gap end,
  registered deviation from Python ZoneInfo fold=0), Chinese
  grammar/clarification questions preserved verbatim.
- src/tasks/reminder_time.py: Python judgement deleted, now
  adapter over src/dual_engine/reminder_time.py
  (local_timezone environment resolution stays as shape/seam);
  ambiguous text keeps NeedsClarification 422, core unavailable
  fails closed 503, never a fabricated run time.
- LICENSE.txt / NOTICE.txt unchanged verbatim copies.

## Dual-engine seventy-eighth batch A: layout ratios core (2026-12-20)
- sidecar/src/layout-ratios.ts: three-zone layout judgement,
  design/contract port after apps/web/src/pages/Shell.tsx,
  shell/chat/chat-column.tsx, pages/shell/resizable-side-panel.tsx
  @ 1cf4ae3349e602973d8212eb30edb941a26698b3 (Apache-2.0; root
  LICENSE/NOTICE; upstream source not checked out or copied; no
  enterprise/ee paths). IPC layout.ratios with Space envelope
  guard (unbound process-global judgement travels under
  global_legacy, payload cross-space claim refused); flag
  wordlist, roster clamp, mobile/desktop resolution and contract
  constants judged in the core (80000-case differential parity vs
  deleted Python, 0 mismatches).
- src/integrations/rakazo/layout_ratios.py: Python judgement
  deleted, now adapter over src/dual_engine/layout_ratios.py
  (env reading, HTTP surface and rendering stay Python; only
  flag code points, decimal-string int width facts and
  truthiness booleans cross IPC); RakazoLayoutDisabled/ValueError
  contracts preserved, core unavailable fails closed, never a
  fabricated layout.
- LICENSE.txt / NOTICE.txt unchanged verbatim copies.

## Dual-engine 224th batch A: computer status core (2026-12-23)
- sidecar/src/computer-status-judgement.ts: computer status
  judgement after apps/api/src/computers/computer-status.ts
  @ 1cf4ae3349e602973d8212eb30edb941a26698b3 (Apache-2.0; root
  LICENSE/NOTICE retained verbatim; no enterprise/ee paths).
  IPC computer.status under the global_legacy envelope (payload
  space_id/computer_status_space_id cross-space claim refused);
  state normalisation, mode, takeover visibility, screen
  availability, slot order and disk-full warning judged in the
  core (80000-case differential parity vs deleted Python, 0
  mismatches).
- src/integrations/rakazo/computer_status.py: Python judgement
  deleted, now adapter over
  src/dual_engine/computer_status_judgement.py (probes in old
  order staged per phase; only truthiness/equality booleans,
  dimension decimal text and float bit patterns cross IPC;
  ids/names/payload values refilled locally by slot); core
  unavailable fails closed, never a fabricated computer status.
- LICENSE.txt / NOTICE.txt unchanged verbatim copies.
