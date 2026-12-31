# Third-party notices — Hermes Agent ports (F line)

This package contains behaviour adapted (re-implemented for Jarvis, no
upstream code copied verbatim, no upstream code executed) from:

- Project: Hermes Agent (NousResearch/hermes-agent)
- Pinned upstream commit: f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785
- Upstream paths: tools/memory_tool.py, tools/memory_tool_store.py
  (bounded_memory.py); tools/skill_manager_tool.py (skill_draft.py);
  tools/skills_guard.py + tools/skills_guard_credentials.py +
  approval/threat_patterns.py (skills_guard.py, tier1-e)
- Upstream NOTICE: none present at repository root at the pinned commit
  (recorded as "none"; if upstream adds one, retain it verbatim here).
- Trademark: the Hermes name is used only for source attribution, not
  as a Jarvis brand. No Nous Research OAuth client credentials are used
  (see the fork notice in the upstream LICENSE).
- Sub-licenses (not assumed repo-wide): the root MIT license above
  covers only the paths registered in SBOM-hermes.json. Upstream
  carries separate licenses elsewhere (desktop fonts under OFL --
  JetBrainsMono/MonaSans/NotoSansThai/Oswald OFL.txt,
  apps/desktop/src/plugins/hermes-bots/LICENSE, and per-item LICENSE
  files across optional-skills/); none of that content is included
  here, and skill/font content must be license-checked per item
  before any future port -- root MIT does not make it usable.

## MIT License

Copyright (c) 2025 Nous Research

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

---

Third-Party Credentials and Fork Notice (upstream LICENSE, retained):
Open-source forks and redistributions of Hermes Agent need their own Google
Cloud OAuth client and must not reuse Nous Research's Google Cloud OAuth
Client ID. A fork's or redistribution's own OAuth client will not get
Connect with Gemini access unless it is approved by Google. The MIT License
above applies to the software source code and does not grant permission to
reuse Nous Research's registered client credentials.

## Modification record

- bounded_memory.py: Hermes profile files become Jarvis Memory Scopes
  (global/user/project/agent) keyed by employee_id/project_id; in-memory
  store with render/parse instead of HERMES_HOME file I/O; approval
  staging with pinned matched entry retained; frozen snapshot retained;
  over-limit writes rejected, never silently pruned; flag
  JARVIS_HERMES_MEMORY_ENABLED default OFF.
- skill_draft.py: SKILL.md frontmatter validation + risk scan produce a
  pending_approval draft only; no skills-directory writes, no
  self-enablement; flag JARVIS_HERMES_SKILL_DRAFT_ENABLED default OFF.
- Dependencies introduced: none (Python standard library only).
- Vendored / third_party components introduced: none.

## Batch 2 (feature/f-hp2-port)

- text_sanitize.py: behaviour adapted (code-level rewrite, not a
  verbatim copy, no upstream code executed) from utils/text.py at the
  same pinned commit f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785
  (tools/ansi_strip.py upstream is only a generated shim to utils.text
  and was not taken); upstream tests tests/utils/test_ansi_strip.py.
  The Unicode-TAG stripping behaviour is credited in the upstream
  source to block/goose#10746; that credit is retained in the module.
- LICENSE.txt in this package is the upstream root LICENSE copied
  verbatim (md5 c7de7da4ec9c9467918a90ba7d616e98, verified against
  `git show HEAD:LICENSE`); upstream NOTICE: none at repository root.
- Flag JARVIS_HERMES_TEXT_SANITIZE_ENABLED default OFF; not wired into
  the Runtime main path. Dependencies introduced: none.

## Wiring (feature/f-wire)

- text_sanitize.py wired into bot-terminal subprocess output
  (src/computer/terminal/local.py since backend-five3 shard A; the old
  src/ai/desktop_control/terminal.py was deleted), flag still default OFF, rollback
  = unset JARVIS_HERMES_TEXT_SANITIZE_ENABLED.
- skill_draft.py risk scan wired into the skill install preview
  (src/gateway/skill_packages.py) as advisory findings, flag
  JARVIS_HERMES_SKILL_DRAFT_ENABLED still default OFF, rollback = unset
  it. Draft creation/approval and bounded_memory remain unwired.
- License/NOTICE/SBOM unchanged; no new dependencies.

## Soak (feature/f-soak)

- text_sanitize.py terminal wiring now also strips Unicode TAG / bidi
  controls and fails open to pre-wire text on any port error; flag
  still default OFF.
- skill_draft.py preview scan fails open (field absent) on any port
  error; flag still default OFF.
- bounded_memory.py content scan wired into account-memory
  write/patch responses as advisory hermes_memory_finding, flag
  JARVIS_HERMES_MEMORY_ENABLED still default OFF, rollback = unset it,
  port errors fail open. The bounded store remains unwired.
- License/NOTICE unchanged; no new dependencies.

## Draft chain (current state; supersedes the flag wording above)

- skill_draft.py parse/scan validation runs in the F-line draft chain
  (src/gateway/skill_draft_chain.py), which is ON by default: flag
  JARVIS_SKILL_DRAFT_CHAIN_ENABLED defaults ON, explicit
  0/false/no/off turns it off. The chain calls parse_skill_markdown +
  scan_skill_text directly, not gated by
  JARVIS_HERMES_SKILL_DRAFT_ENABLED. Rollback of the chain =
  JARVIS_SKILL_DRAFT_CHAIN_ENABLED=0; unsetting the Hermes flag does
  not stop chain validation.
- JARVIS_HERMES_SKILL_DRAFT_ENABLED (default OFF) gates only
  create_skill_draft and the skill-install-preview advisory scan;
  rollback of that preview wiring = unset it, as recorded above.
- Third live path (audit completion): POST /learn/drafts in
  src/gateway/skills.py also calls parse_skill_markdown
  unconditionally for frontmatter pre-parsing; format errors fall
  through to the draft-chain validation above. This path is not
  gated by JARVIS_HERMES_SKILL_DRAFT_ENABLED either.
- License/NOTICE unchanged; no new dependencies.

## Core fusion (2026-12-19; supersedes flag/wiring wording above)

- All three Hermes flags default ON; explicit `0/false/no/off` is the
  per-module rollback. Historical sections above record earlier states.
- bounded_memory.py: the in-memory `BoundedMemoryStore` (a second
  memory truth without Space isolation) was deleted. The module is now
  the memory kernel's bounded curated layer: persistence only through
  the kernel (`hermes:curated:` keys), `space_id` required
  fail-closed, advisory scan in account-memory responses, bounded
  rendering in chat recall injection.
- text_sanitize.py: default on in the bot terminal and in desktop
  gateway-failure evidence lines (the weaker local ANSI regex there
  was deleted; one implementation).
- skill_draft.py: install-preview risk scan default on (advisory);
  drafts remain `pending_approval`, findings block approval.
- arg_coercion.py (new): behaviour adapted from upstream
  `tools/arg_coercion.py` at the same pinned commit; schema-guided
  tool-argument repair, applied before the permission/approval gate
  in chat dispatch and idempotently in the tool registry.
- License/NOTICE unchanged (MIT, Copyright (c) 2025 Nous Research);
  no new dependencies, no upstream code copied verbatim or executed.

- src/model_gateway/provider_normalization.py (backend-five shard C,
  2026-12-19): scoped-registry mechanics adapted from upstream
  agent/provider_registry.py at the pinned commit; scope re-bound to
  JARVIS Space isolation, plus JARVIS canonical provider-id table,
  credential-ref redaction, and explicit pricing (unpriced never 0).
  Always on, no feature flag, no new dependencies. Registered in
  SBOM-hermes.json.

- src/ai/runtime_scope.py + src/ai/runtime_self_protection.py
  (backend-five batch2 shard A, 2026-12-19): runtime scope core
  adapted from upstream hermes_scope.py (tenant -> JARVIS Space,
  profile-home/secret/terminal state dropped) and approval-floor
  self-protection adapted from agent/runtime_self_protection.py
  (hosted-sandbox hook removed), same pinned commit. Always on, no
  feature flag, no new dependencies. Registered in SBOM-hermes.json.

- src/ai/delegation_registry.py (backend-five batch3 shard C,
  2026-12-19): delegation registration sole surface adapted from
  upstream agent/subagents/registry.py (active/recent bounded registry,
  spawn pause, ancestor depth cap 8) at the same pinned commit;
  JARVIS Space ownership + cross-Space fail-closed + chain cycle/depth
  layer new. Always on, no feature flag, no new dependencies.
  Registered in SBOM-hermes.json.
- src/computer/terminal/ (backend-five batch3 shard A, 2026-12-19):
  Terminal sole authority. approval/detection 23 modules direct-ported
  (MIT header per file; import paths rewritten; hermes-home spellings
  also cover the JARVIS home; SHELL_RC_FILES inlined; strip_ansi bound
  to the already-ported text_sanitize). terminal_backends local face
  adapted (local/environment/foreground/output/streams, lifecycle,
  terminal_scope/teardown_scope, workspace_paths, local_env_policy,
  env_passthrough, local_secret_handoff, environment_session_env,
  process_registry ownership/termination/env_scope/env_log,
  credential_files, config, path_utils direct-ported). Not ported or
  enabled: cloud terminal (daytona/modal/vercel), docker/ssh remote
  backends, sudo password injection/askpass, cua-driver,
  self_repo_guard, sudo_stdin, PTY/winpty process registry body.
  Space-bound actions fail closed; sensitive commands always ask
  under all four permission_center approval tiers; credentials only
  via vault short-lived injection, never persisted or logged.
  Registered in SBOM-hermes.json (9 terminal components).

## Dual-engine ninth batch A: skill draft core (2026-12-19)
- sidecar/src/skill-draft.ts: port of tools/skill_manager_tool.py
  @ f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785 (MIT; repository
  root LICENSE is MIT and covers tools/, no enterprise/ee paths,
  no upstream root NOTICE at the pinned commit). IPC skill.draft
  with Space envelope guard (unbound principal-scoped callers
  travel under global_legacy, payload cross-space claim
  refused); YAML syntax parsing stays Python PyYAML shape
  extraction, validation/risk-scan/state judgement in TS.
- skill_draft.py: Python judgement deleted, now adapter over
  src/dual_engine/skill_draft.py; core unavailable fails closed
  503, never a fabricated clean scan/valid document/approval;
  draft-chain fail-open validation deleted.
- LICENSE.txt unchanged verbatim copy.

## Dual-engine sixteenth batch A: data retention core (2026-12-19)
- sidecar/src/data-retention.ts: bounded-memory retention judgement
  form after tools/memory_tool.py and tools/memory_tool_store.py
  @ f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785 (MIT; repository
  root LICENSE is MIT and covers tools/, no enterprise/ee paths,
  no upstream root NOTICE at the pinned commit). IPC
  data.retention with Space envelope guard (global daily cleanup
  travels under global_legacy, payload space_id/
  retention_space_id cross-space claim refused); JARVIS retention
  judgement (settings validation, four cutoffs, brief expiry
  classification) preserved verbatim (320-case differential
  parity vs deleted Python, 0 mismatches).
- src/data_retention.py: Python judgement deleted, now adapter
  over src/dual_engine/data_retention.py; env/path shape
  extraction, SQLite deletes, file deletes and the daily
  schedule stay Python; core unavailable fails closed (daily job
  raises and retries, nothing deleted), never a fabricated
  verdict.
- LICENSE.txt unchanged verbatim copy.
## Core fusion batch3 shard D (2026-12-19): session lifecycle

- session_lifecycle.py (new): behaviour adapted from upstream
  `agent/runtime_session_lifecycle.py`, `agent/runtime_session_store.py`
  and `agent/session_persistence.py` at the same pinned commit (MIT).
  The upstream worker-RPC facade and AIAgent flush mixin were not
  transplanted (single-process Jarvis; no second session truth); the
  lifecycle model is implemented on `chat_sessions` in
  `src/ai/conversation_store.py`, wired in `src/gateway/chat.py` with
  Space write-once binding and ended-session send refusal.
- Flag JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED defaults ON; explicit
  0/false/no/off rolls back the gateway lifecycle wiring only.
- License/NOTICE unchanged (MIT, Copyright (c) 2025 Nous Research);
  no new dependencies, no upstream code copied verbatim or executed.
## Dual-engine eighty-first batch A: delegation registry core (2026-12-20)
- sidecar/src/delegation-registry.ts: registry model after
  agent/subagents/registry.py + agent/delegation_registry.py
  @ f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785 (MIT; root LICENSE MIT,
  no enterprise/ee paths, no upstream root NOTICE). IPC
  delegation.registry with Space envelope guard (global_legacy bucket,
  payload space_id/delegation_registry_space_id cross-space claim
  refused); JARVIS delegation admission rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
