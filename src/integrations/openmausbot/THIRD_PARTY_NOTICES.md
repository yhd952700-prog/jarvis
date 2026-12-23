# Third-party notices — OpenMausBot ports (F line)

This package contains one design / contract port (creation_draft.py,
behaviour re-implemented for Jarvis from the F-line preparation
documents) and two code-level rewrites (adaptive_poll.py,
admin_scope.py, TypeScript -> Python from plain-text reading; no
upstream code copied verbatim, no upstream code executed, upstream
source not checked out beyond plain-text reading) of:

- Project: OpenMausBot (milind-soni/OpenMausBot)
- Copyright: Copyright 2026 Milind Soni and OpenMausBot contributors
  (upstream root NOTICE, retained here)
- Upstream basis registered in preparation docs: DESIGN.md creation
  flow (New bot + /setup interview) (creation_draft.py)
- License: Apache License, Version 2.0, with one carve-out stated in
  upstream LICENSING.md: everything under the upstream
  ``enterprise/`` directory is source-available under a separate
  enterprise license, not Apache-2.0. That directory was never
  checked out, read, run, or used as a design basis for this port,
  and nothing from it is included here.
- Redistribution must include the full Apache-2.0 license text,
  retain copyright/attribution notices and the upstream NOTICE,
  and mark changed files as modified (Apache-2.0 section 4). The
  full license text is bundled verbatim as LICENSE.txt and the
  upstream NOTICE verbatim as NOTICE.txt in this package
  (md5-verified copies).
- Trademark: the OpenMausBot and MausBot names and the mascot are
  trademarks of Supamaus Software Private Limited (upstream
  LICENSING.md); Apache-2.0 grants no trademark rights. The name is
  used here only for source attribution; no name, logo, mascot,
  body asset, or brand font is used as Jarvis branding. Jarvis
  mascot family 01-14 and the Jarvis body are unchanged.

## Upstream NOTICE (retained in summary)

The upstream root NOTICE records that OpenMausBot was relicensed
from MIT to Apache-2.0 with contributor consent, and lists bundled
third-party components under their own licenses (among others T3
Code, Cache Tax, hermes-official-plugins, hpke-js, psychoscript,
WebRTC, Simple Icons, Lobe Icons, models.dev, OpenCode, Puppeteer,
Hermes Agent, MiniMock, Lucide, noVNC, Vexa, Open Bot Avatar).
None of those components, and no upstream code, is included in this
package; the upstream NOTICE is reproduced in full as NOTICE.txt
in this package. The NOTICE also records the Google Antigravity ACP
integration adaptation statement (release/installation/profile
adaptation); no Antigravity/ACP driver code is included here, and
any future ACP-driver port must retain that statement. The upstream
commercial license-validation code (server/license-*.ts) is not
ported, not borrowed from, and never registered as a usable port;
the enterprise/ carve-out above likewise stays excluded.

## Modification record

- creation_draft.py: the zero-form one-sentence entry is adapted to
  the Jarvis confirmation gate — a draft allocates no employee_id,
  binds no model/permissions, and only confirmation calls the single
  Registry employee_create entry point (injected callback); avatar
  choice is mascot family 01-14, body 00 not selectable; advanced
  settings are reference keys only, secrets are rejected. Wired
  (feature/openmaus-wire) into src/gateway/workbench.py
  POST /v1/workbench/bots/creation-drafts (+confirm/discard):
  drafts are held owner-scoped in gateway memory and confirmation
  calls the real Bot creation path (_create_bot ->
  WorkbenchStore.create_bot) via the injected callback.
  Flag JARVIS_OPENMAUSBOT_CREATION_DRAFT_ENABLED, default ON
  (explicit 0/false/no/off disables; endpoints then return 503).
- Dependencies introduced: none (Python standard library only).
- Vendored / third_party components introduced: none.

## Code-level true port (feature/f-true-port, 2026-12-16)

- adaptive_poll.py: code-level rewrite (TypeScript -> Python) of
  src/lib/adaptive-poll.ts @ a6a2b8b, read as plain text only (not
  checked out, not executed, not imported). The source file carries
  no copyright header; the root NOTICE does not mention this file.
  The upstream enterprise/ directory was never checked out, read, or
  copied. Schedule/cancel semantics carried over item by item;
  modified files are marked as modified in the module docstring
  (Apache-2.0 section 4(b)). Flag
  JARVIS_OPENMAUSBOT_ADAPTIVE_POLL_ENABLED, default ON since wiring
  (feature/openmaus-wire) into the preview-server idle watchdog
  (src/ai/preview_server.py), replacing its fixed 5-second poll
  loop; explicit 0/false/no/off disables and restores the legacy
  loop.
- LICENSE.txt / NOTICE.txt: verbatim copies of the upstream root
  LICENSE / NOTICE (true copies, license text only).

## Code-level true port batch 2 (feature/f-true2-port, 2026-12-16)

- admin_scope.py: code-level rewrite (TypeScript -> Python) of
  src/lib/admin-scope.ts @ a6a2b8b, read as plain text only (not
  checked out, not executed, not imported). The source file carries
  no copyright header; the root NOTICE does not mention this file.
  The upstream enterprise/ directory was never checked out, read, or
  copied. Refusal predicate (status 403 + "lacks the admin scope")
  and per-route refusal latch carried over item by item; modified
  files are marked as modified in the module docstring (Apache-2.0
  section 4(b)). Flag JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED, default
  OFF; not wired into any API client, session, or Runtime path.
- LICENSE.txt / NOTICE.txt: verbatim copies of the upstream root
  LICENSE / NOTICE (true copies, license text only; md5 re-verified
  against upstream this batch).

## Core fusion (2026-12-19, supersedes creation_draft/admin_scope above)
- creation_draft.py: now a code-level rewrite of upstream
  src/lib/bot-creation-draft.ts @ a6a2b8b (BotCreationDraft:
  template profile/memory/skills/routines, consent split from
  profile in patch(), export(), dispose(), created-bot operations
  refused), replacing and deleting the earlier Jarvis design-port
  flat draft. Jarvis boundary adaptations are listed in the module
  docstring. Wired into draft/patch/confirm/discard endpoints,
  flag default ON.
- admin_scope.py: flag default ON (explicit off/garbage disables);
  refusal latch gains a 60s TTL and bounded store (upstream latches
  forever) so an admin grant becomes visible in the tray; route key
  includes gateway base URL + token fingerprint.
- No new dependencies; enterprise/ still never read or copied.

## Core fusion batch 2 (2026-12-19)
- activity.py: code-level rewrite of
  packages/phone-protocol/src/activity.ts + server/activity.ts
  label derivation @ a6a2b8b (ActivityRow/ActivityOutcome),
  wired into workbench bots list + activity endpoint + frontend.
  enterprise/ still never read or copied; no new dependencies.

## Backend-five Event Bus (2026-12-19)
- src/kernels/event/__init__.py + src/gateway/events.py: stream
  cursor/heartbeat (server/host/event-stream-cursor.ts), SSE fanout
  backpressure/ephemeral-drop (server/sse-fanout.ts), bounded queue/
  listener isolation/drop stats (server/harness/bus.ts), event feed
  frame shape (server/routes/event-feed.ts) @ a6a2b8b, rewritten
  TS->Python. JARVIS Space/approval layer on top; duplicate
  workflow/event_bus and distribution/msg_bus+bus_backends deleted.
  No new dependencies; enterprise/ never read or copied.

## Backend-five batch 3 shard E: dual-engine Node sidecar (2026-12-19)
- sidecar/src/approval/{computer-asks,computer-ask,
  safety-floor,safety-floor-gate}.ts + sidecar/src/security/permission-command.ts
  (converged into the single top-level sidecar, shard E 2026-12-19): source port
  of server/computer-asks.ts, packages/phone-protocol/src/computer-ask.ts,
  server/drivers/permission-command.ts, server/safety-floor.ts and
  server/safety-floor-gate.ts @ a6a2b8b, running as the approval face
  of the Node sidecar (Apache-2.0; modified files marked in their
  headers, section 4(b)). enterprise/ and license-* not read, not
  ported. LICENSE.txt / NOTICE.txt unchanged verbatim copies.

## Backend five-fusion batch 4: sidecar convergence (2026-12-19)
- The shard-E approval face above now lives in the single dual-engine
  sidecar at sidecar/src/approval/ (approval.validate IPC op);
  permission-command single copy at sidecar/src/security/.
  src/computer/sidecar deleted. enterprise/ still excluded.

## Dual-engine tenth batch A: skill package plan core (2026-12-19)
- sidecar/src/skill-package-plan.ts: port of
  electron/skill-folder-plan.mjs
  @ a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11 (Apache-2.0; root
  LICENSE Apache-2.0, LICENSING.md states everything outside
  enterprise/ is Apache-2.0, enterprise/ never read or used; root
  NOTICE). IPC skill.package with Space envelope guard (unbound
  principal-scoped callers travel under global_legacy, payload
  cross-space claim refused); JARVIS whole-package refusal, suffix
  whitelist and install limits in TS.
- src/gateway/skill_install.py: Python judgement deleted, now
  adapter over src/dual_engine/skill_package.py; extraction and
  streaming counters enforce the TS plan limits; core unavailable
  fails closed 503, never a fabricated plan.
- LICENSE.txt / NOTICE.txt unchanged verbatim copies.

## Dual-engine 225th batch A: activity rows core (2026-12-23)
- sidecar/src/activity-rows-judgement.ts: activity rows
  judgement after packages/phone-protocol/src/activity.ts and
  server/activity.ts
  @ a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11 (Apache-2.0; root
  LICENSE/NOTICE retained verbatim; no enterprise/ee paths).
  IPC activity.rows under the global_legacy envelope (payload
  space_id/activity_rows_space_id cross-space claim refused);
  tool label derivation, toolkit names, outcome validation,
  offline state, task outcome mapping and seq clamp judged in
  the core (80000-case differential parity vs deleted Python, 0
  mismatches).
- src/integrations/openmausbot/activity.py: Python judgement
  deleted, now adapter over
  src/dual_engine/activity_rows_judgement.py (probes in old
  order; only truthiness/membership booleans, per-character
  classes, matched enum text and seq decimal text cross IPC;
  ids/timestamps/labels/summaries refilled locally by slot);
  core unavailable fails closed, never a fabricated activity.
- LICENSE.txt / NOTICE.txt unchanged verbatim copies.
