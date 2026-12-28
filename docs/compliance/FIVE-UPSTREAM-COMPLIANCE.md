# JARVIS 五家上游合规总清单（F 线移植）
本文件由 `scripts/build_five_upstream_compliance.py` 机械合并生成：五家上游移植包（hermes / openclaw / openmausbot / paperclip / rakazo，位于 `src/integrations/<house>/`）各自的 THIRD_PARTY_NOTICES.md、SBOM-<house>.json、LICENSE.txt 与 NOTICE.txt（如有）原文逐字嵌入，每份附源路径与 md5，不改写、不摘要、不删减。源文件变更后重跑脚本同步；`--check` 可验漂移。
同目录的 THIRD-PARTY-NOTICES.txt 与 sbom-cyclonedx.json 是安装包生成清单（Python 依赖与运行时组件），与本清单互补，本脚本不触碰它们。OpenMausBot 的 `enterprise/` 目录从未检出或读取，不在本清单内。
## 索引
- Hermes Agent (NousResearch/hermes-agent) — `src/integrations/hermes/`
- OpenClaw — `src/integrations/openclaw/`
- OpenMausBot (milind-soni/OpenMausBot) — `src/integrations/openmausbot/`
- Paperclip — `src/integrations/paperclip/`
- Rakazo — `src/integrations/rakazo/`

## Hermes Agent (NousResearch/hermes-agent)
移植包：`src/integrations/hermes/`

#### `src/integrations/hermes/THIRD_PARTY_NOTICES.md` (md5 `7045875991510736dde0c4d6ef2e2b5b`, 13868 bytes, verbatim)

````markdown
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
````

#### `src/integrations/hermes/SBOM-hermes.json` (md5 `81479784a377d12211a7199fea785e01`, 33608 bytes, verbatim)

````json
{
  "sbom_entry": "jarvis-f-hermes-first-batch",
  "note": "Per-module SBOM registration (source of truth for the ported-upstream components). Merged into the root CycloneDX SBOM docs/compliance/sbom-cyclonedx.json by scripts/generate_sbom.py (ported-components step reads this file); do not hand-edit the generated root inventory.",
  "upstream": {
    "project": "Hermes Agent",
    "repository": "NousResearch/hermes-agent",
    "commit": "f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785",
    "license": "MIT",
    "copyright": "Copyright (c) 2025 Nous Research",
    "notice": "none present at repository root at pinned commit",
    "trademark": "name used for source attribution only"
  },
  "modules": [
    {
      "jarvis_path": "src/integrations/hermes/bounded_memory.py",
      "upstream_paths": [
        "tools/memory_tool.py",
        "tools/memory_tool_store.py"
      ],
      "license": "MIT",
      "feature_flag": "JARVIS_HERMES_MEMORY_ENABLED (default on; explicit 0/false/no/off rolls back)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Core fusion 2026-12-19: in-memory BoundedMemoryStore (second memory truth, no Space) DELETED; module is now the memory kernel's bounded curated layer (scan/bounds/delimiter/frozen snapshot), persistence only via kernel.store/recall under hermes:curated: keys, space_id required fail-closed (B-11), global=within-Space. Content scan advisory in account-memory write/patch responses, default on, fail-open; chat recall injection renders through bound_curated_texts.",
      "wired_into": [
        "src/gateway/account_memory.py",
        "src/ai/jarvis.py",
        "src/gateway/workbench.py"
      ],
      "wiring_status": "wired default-on: (1) account-memory advisory scan; (2) chat recall injection bounded rendering + kernel curated render for the bot Space; curated add/patch/remove are kernel-layer APIs for authorised runtime callers (no new user tool/UI writer yet) + curated-memory API/UI (batch2)",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "behaviour port (re-implemented for Jarvis; no upstream code copied verbatim)"
    },
    {
      "jarvis_path": "src/integrations/hermes/skill_draft.py",
      "upstream_paths": [
        "tools/skill_manager_tool.py"
      ],
      "license": "MIT",
      "feature_flag": "JARVIS_HERMES_SKILL_DRAFT_ENABLED (default on; explicit 0/false/no/off rolls back; gates create_skill_draft + install-preview advisory scan). Draft-chain validation runs by default under JARVIS_SKILL_DRAFT_CHAIN_ENABLED (default on)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Dual-engine ninth batch: Python judgement deleted; adapter over sidecar/src/skill-draft.ts (IPC skill.draft, Hermes MIT @f475d8c5 tools/skill_manager_tool.py, directory licence root LICENSE MIT covers tools/) via src/dual_engine/skill_draft.py. YAML syntax parsing stays Python PyYAML shape extraction; validation/risk-scan/approve-reject judgement in TS; core unavailable fails closed 503, never a fabricated clean scan/valid document/approval; draft-chain fail-open validation deleted (core fault rejects). Draft-only, no skills-directory writes, no self-enablement, immutable IDs.",
      "wired_into": [
        "src/dual_engine/skill_draft.py",
        "src/gateway/skill_packages.py",
        "src/gateway/skill_draft_chain.py",
        "src/gateway/skills.py",
        "src/gateway/workbench.py"
      ],
      "wiring_status": "wired default-on: (1) skill install preview risk scan in skill_packages.py via TS skill-draft core (advisory, findings field honestly absent when core down); (2) skill-draft chain validation parse+scan in skill_draft_chain.py via TS core (JARVIS_SKILL_DRAFT_CHAIN_ENABLED default on, core fault fail-closed rejects); (3) POST /learn/drafts frontmatter parse in skills.py via TS core. Drafts stay pending_approval; risk findings block approval.",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "dual-engine TS core port (upstream semantics in sidecar; Python adapter only)"
    },
    {
      "jarvis_path": "src/integrations/hermes/text_sanitize.py",
      "upstream_paths": [
        "utils/text.py"
      ],
      "upstream_tests": [
        "tests/utils/test_ansi_strip.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "feature_flag": "JARVIS_HERMES_TEXT_SANITIZE_ENABLED (default on; explicit 0/false/no/off rolls back)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Code-level rewrite (not verbatim, no upstream code executed); default on, wired into bot-terminal subprocess output and desktop gateway-failure evidence lines (replacing the weaker local ANSI regex in src/desktop/gateway_failure.py -- one implementation); TAG/bidi stripping composed in, fail-open on port error; Unicode-TAG behaviour credited upstream to block/goose#10746, credit retained.",
      "wired_into": [
        "src/desktop/gateway_failure.py",
        "src/computer/terminal/local.py",
        "src/computer/terminal/detection/patterns.py"
      ],
      "wiring_status": "wired default-on: bot-terminal subprocess output + desktop gateway-failure evidence lines (fail-open)",
      "notice_file": null,
      "port_type": "rewrite (code-level; no upstream text copied verbatim)"
    },
    {
      "jarvis_path": "src/integrations/hermes/arg_coercion.py",
      "upstream_paths": [
        "tools/arg_coercion.py"
      ],
      "license": "MIT",
      "feature_flag": "none (always on; schema-guided, conservative, idempotent)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Core fusion 2026-12-19: behaviour re-implemented as a pure (schema,args) function; no registry lookup, no argument-value logging, input dict never mutated, JSON-string length cap. Chat dispatch coerces BEFORE the permission/approval gate (approver sees executed args); registry re-applies idempotently before permission/schema validation. Undeclared fields (vault_ref) untouched; enum/additionalProperties/required still enforced after.",
      "wired_into": [
        "src/ai/jarvis.py",
        "src/ai/tool_registry.py"
      ],
      "wiring_status": "wired default-on: tool execution argument repair on chat dispatch (pre-gate) and registry execute (pre-validation)",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "behaviour port (re-implemented for Jarvis; no upstream code copied verbatim)"
    },
    {
      "jarvis_path": "src/model_gateway/provider_normalization.py",
      "upstream_paths": [
        "agent/provider_registry.py"
      ],
      "license": "MIT",
      "feature_flag": "none (always on; provider-id normalization/resolution core)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Backend-five shard C 2026-12-19: Hermes scoped-registry engine (global+per-scope maps, lock, snapshot/restore, generation) adapted with scope bound to JARVIS Space semantics (cross-Space invisible/unusable fail-closed, global only when explicitly registered); JARVIS layer adds canonical provider-id alias table (unknown ids raise, never mock), credential_ref redaction, explicit Pricing (unpriced raises, never 0). Replaces duplicate alias tables + mock fallback in src/providers/registry.py and zero-price fallback in src/model_gateway/cost_optimizer.py. No credential values stored or logged; no approval semantics changed.",
      "wired_into": [
        "src/providers/registry.py",
        "src/model_gateway/provider_adapter.py",
        "src/model_gateway/cost_optimizer.py",
        "src/model_gateway/__init__.py"
      ],
      "wiring_status": "wired default-on for provider-id normalization/resolution in model_gateway + providers; Model Hub adapter-type normalization remains B-13 surface and is to consume this core at B-13 merge (not touched here to avoid collision)",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "adapted port (registry mechanics adapted; JARVIS Space/pricing/credential layer new)"
    },
    {
      "jarvis_path": "src/ai/runtime_scope.py",
      "upstream_paths": [
        "hermes_scope.py"
      ],
      "upstream_tests": [
        "tests/agent/test_runtime_scope.py"
      ],
      "license": "MIT",
      "feature_flag": "none (always on; runtime Space scope binding core)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Backend-five batch2 shard A 2026-12-19: upstream scope value types + context-local state slot + push/pop/replay + carry ported; tenant renamed to JARVIS space (GLOBAL_SPACE=global_legacy bucket), is_local->is_global, profile-home/secret/terminal state fields dropped (secrets stay in vault); JARVIS layer adds bind_space_scope (cross-Space rebind refused fail-closed, can_administer default False) and approval_floor_block. TurnScope/Fence kept as session interface only; session store/persistence not touched (Session shard).",
      "wired_into": [
        "src/ai/agent_runtime.py",
        "src/ai/resident_pump.py"
      ],
      "wiring_status": "wired default-on: AgentRuntime.run_goal binds scope for the whole run (cross-Space run refused before execution); ResidentPump binds scope around item execution and refuses cross-Space items; Jarvis-O runtime facade re-exports AgentRuntime+runtime_scope",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "adapted port (core mechanics ported; JARVIS Space/approval layer new)"
    },
    {
      "jarvis_path": "src/ai/runtime_self_protection.py",
      "upstream_paths": [
        "agent/runtime_self_protection.py"
      ],
      "upstream_tests": [
        "tests/agent/test_runtime_self_protection.py"
      ],
      "license": "MIT",
      "feature_flag": "none (always on; approval floor)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Backend-five batch2 shard A 2026-12-19: ported with Hermes->JARVIS naming; hosted-sandbox lexical-path hook (terminal_backends.hosted_scope) removed, no such layer in JARVIS; approval-floor wiring point is src.ai.runtime_scope.approval_floor_block, enforced in ResidentPump._run_item (deleting own interpreter/venv blocked outright, never approvable).",
      "wired_into": [
        "src/ai/runtime_scope.py",
        "src/ai/resident_pump.py"
      ],
      "wiring_status": "wired default-on as approval floor in resident pump item execution",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "adapted port (near-verbatim; naming + one hook removal)"
    },
    {
      "jarvis_path": "src/ai/delegation_registry.py",
      "upstream_paths": [
        "agent/subagents/registry.py",
        "agent/delegation_registry.py"
      ],
      "upstream_tests": [],
      "license": "MIT",
      "feature_flag": "none (always on; delegation registration sole surface)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Backend-five batch3 shard C 2026-12-19 (序6 Orchestrator convergence): live-subagent registry model adapted (active table + bounded FIFO recent cap 200 + spawn-pause + ancestor depth cap MAX_ANCESTOR_HOPS=8); upstream steer/stop control plane and gateway authority capture not ported (Hermes-internal deps). JARVIS layer: every delegation carries space_id + parent/child agent ownership, cross-Space delegation refused fail-closed, delegation chain via contextvar for cycle/depth protection across nested orchestration. TeamOrchestrator (Orchestrator sole authority) registers before every dispatch; duplicate dispatch/planning surfaces committee.py, specialized_agents.py, planner/ deleted (production callers zero, ten-check).",
      "wired_into": [
        "src/ai/orchestration.py"
      ],
      "wiring_status": "wired default-on: TeamOrchestrator registers each member dispatch (cross-Space/cycle/depth rejected before runner, no substitute); kernel_tools refuses mixed-Space groups; agent_goal propagates bot space_id",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "adapted port (registry mechanics adapted; JARVIS Space/chain layer new)"
    },
    {
      "component_name": "terminal_detection",
      "jarvis_path": "src/computer/terminal/detection/patterns.py",
      "upstream_paths": [
        "approval/detection/ansi_c.py",
        "approval/detection/applescript.py",
        "approval/detection/config_set.py",
        "approval/detection/env_split.py",
        "approval/detection/fetch_exec.py",
        "approval/detection/git_options.py",
        "approval/detection/grep_spans.py",
        "approval/detection/hermes_store.py",
        "approval/detection/home_fold.py",
        "approval/detection/parser_budget.py",
        "approval/detection/patterns.py",
        "approval/detection/pipe_launchers.py",
        "approval/detection/quoted_args.py",
        "approval/detection/quoted_newlines.py",
        "approval/detection/remote_power.py",
        "approval/detection/remote_vcs.py",
        "approval/detection/shell_heredoc.py",
        "approval/detection/shell_tokens.py",
        "approval/detection/variation_selectors.py",
        "approval/detection/windows_hardline.py",
        "approval/detection/wmic.py",
        "approval/detection/wrappers.py"
      ],
      "license": "MIT",
      "feature_flag": "none (always on; terminal execution itself flag-gated default off)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Backend-five batch3 shard A 2026-12-19: 22 detection modules direct-ported (deny_projection port removed 2026-12-19 backend-five9 shard A: zero consumers, approvals.deny glob config does not exist and host_command command_glob is retired in favour of program/subcommands/arg_patterns, so the projection had no matcher to feed and keeping it would invite a second approval surface) (MIT header per file) into src/computer/terminal/detection/; import paths rewritten, hermes-home spellings also cover JARVIS home, SHELL_RC_FILES inlined, strip_ansi bound to already-ported text_sanitize. Not ported: self_repo_guard (hermes_cli coupling; JARVIS self-protection already in runtime_self_protection), sudo_stdin (secret_scope coupling; sudo always-ask in risk layer).",
      "wired_into": [
        "src/computer/terminal/risk.py"
      ],
      "wiring_status": "wired default-on: every bot-terminal and owner-shell command risk-scanned; hardline refused, sensitive always asks",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "adapted port (see modifications)"
    },
    {
      "component_name": "terminal_risk_gate",
      "jarvis_path": "src/computer/terminal/risk.py",
      "upstream_paths": [
        "approval/detection/patterns.py",
        "approval/gate.py",
        "approval/floors.py"
      ],
      "license": "MIT",
      "feature_flag": "none (always on; terminal execution itself flag-gated default off)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "JARVIS layer over ported detection: risk levels safe/dangerous/sensitive/hardline mapped to permission_center four approval tiers (sensitive/hardline always ask, all tiers); sudo bound to always-ask approval, sudo password injection not enabled. gate.py is the owner-shell gate succeeding deleted src/automation/shell.py (space_id required fail-closed).",
      "wired_into": [
        "src/computer/terminal/service.py",
        "src/gateway/automation.py"
      ],
      "wiring_status": "wired default-on in bot terminal + owner shell gate",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "adapted port (see modifications)"
    },
    {
      "component_name": "terminal_local",
      "jarvis_path": "src/computer/terminal/local.py",
      "upstream_paths": [
        "terminal_backends/local.py",
        "terminal_backends/environment.py",
        "terminal_backends/environment_foreground.py",
        "terminal_backends/environment_output.py",
        "terminal_backends/streams.py"
      ],
      "license": "MIT",
      "feature_flag": "none (always on; terminal execution itself flag-gated default off)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Local-environment face adapted (upstream local.py/environment.py couple to hermes_cli/gateway/psutil/pty; not copied wholesale): argv-only execution, per-Space cwd confinement, secret-stripped child env, vault-injected values scrubbed from output, timeout kills process group, output cap + text_sanitize. Cloud/docker/ssh backends not ported/enabled. Batch4 shard B: broker/owner-shell cut over to this face (use_shell via shell binary argv, missing space fail-closed); config timeout/output caps now honoured.",
      "wired_into": [
        "src/computer/terminal/service.py",
        "src/ai/host_command/local_executor.py",
        "src/gateway/automation.py"
      ],
      "wiring_status": "wired: sole host/shell execution face (bot terminal + host_command broker default executor + owner shell; old dual faces deleted backend-five batch4 shard B); per-command approval gates unchanged",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "adapted port (see modifications)"
    },
    {
      "component_name": "terminal_service",
      "jarvis_path": "src/computer/terminal/service.py",
      "upstream_paths": [
        "terminal_backends/lifecycle.py",
        "terminal_backends/terminal_scope.py",
        "approval/gate.py"
      ],
      "license": "MIT",
      "feature_flag": "none (always on; terminal execution itself flag-gated default off)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Per-bot terminal session service succeeding deleted src/ai/desktop_control/terminal.py: Space-bound sessions (missing/cross Space fail-closed), per-command workflow approval with command+space+secret-names hash binding, hardline never creates approval, vault secret names only in approval, values injected at execution instant. Batch4 shard B: vault secret_provider wired in production default (vault_provider.py, env-entry name references + credential approval claim/finalize/complete; unapproved builds request, terminal approval not burned).",
      "wired_into": [
        "src/gateway/desktop_control.py"
      ],
      "wiring_status": "wired: /v1/desktop-control per-bot terminal (flag default off)",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "adapted port (see modifications)"
    },
    {
      "component_name": "terminal_env_policy",
      "jarvis_path": "src/computer/terminal/env_policy.py",
      "upstream_paths": [
        "terminal_backends/local_env_policy.py",
        "terminal_backends/env_passthrough.py",
        "terminal_backends/local_secret_handoff.py",
        "terminal_backends/environment_session_env.py"
      ],
      "license": "MIT",
      "feature_flag": "none (always on; terminal execution itself flag-gated default off)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Child-env secret scrub + passthrough registry adapted (secret-looking names can never passthrough); vault short-lived injection + output value scrubbing. No secret values persisted or logged. Batch4 shard B: vault_provider lease injects at execution instant, values scrubbed from output, never logged/persisted/sidecar.",
      "wired_into": [
        "src/computer/terminal/local.py"
      ],
      "wiring_status": "wired default-on in local execution",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "adapted port (see modifications)"
    },
    {
      "component_name": "terminal_workspace_scope",
      "jarvis_path": "src/computer/terminal/workspace.py",
      "upstream_paths": [
        "terminal_backends/workspace_paths.py",
        "terminal_backends/terminal_scope.py",
        "terminal_backends/teardown_scope.py",
        "terminal_backends/hosted_scope.py"
      ],
      "license": "MIT",
      "feature_flag": "none (always on; terminal execution itself flag-gated default off)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Per-Space workspace directories + path confinement + contextvar terminal scope (cross-Space bind refused). scope.py/lifecycle.py/config.py in same package carry scope/lifecycle/config faces; cloud/hosted scope not enabled.",
      "wired_into": [
        "src/computer/terminal/service.py",
        "src/computer/terminal/local.py"
      ],
      "wiring_status": "wired default-on",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "adapted port (see modifications)"
    },
    {
      "component_name": "terminal_process_registry",
      "jarvis_path": "src/computer/terminal/process_registry.py",
      "upstream_paths": [
        "terminal_backends/process_registry.py",
        "terminal_backends/process_registry_ownership.py",
        "terminal_backends/process_registry_termination.py",
        "terminal_backends/process_registry_env_scope.py",
        "terminal_backends/process_registry_env_log.py"
      ],
      "license": "MIT",
      "feature_flag": "none (always on; terminal execution itself flag-gated default off)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Ownership/termination face adapted: registry of locally spawned processes with space/bot/session ownership, per-Space emergency termination (process-group TERM then KILL), cross-Space terminate refused. PTY/winpty registry body not ported (ptyprocess/winpty/gateway coupling).",
      "wired_into": [
        "src/computer/terminal/local.py"
      ],
      "wiring_status": "wired default-on",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "adapted port (see modifications)"
    },
    {
      "component_name": "terminal_credential_files",
      "jarvis_path": "src/computer/terminal/credential_files.py",
      "upstream_paths": [
        "terminal_backends/credential_files.py"
      ],
      "license": "MIT",
      "feature_flag": "none (always on; terminal execution itself flag-gated default off)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Local face adapted: per-Space credential-file path registry with containment checks; never reads/copies file contents, no container mounts. Credential values only via vault injection.",
      "wired_into": [
        "src/computer/terminal/__init__.py"
      ],
      "wiring_status": "registered API; no production caller yet (vault injection is the live credential path)",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "adapted port (see modifications)"
    },
    {
      "component_name": "terminal_path_utils",
      "jarvis_path": "src/computer/terminal/path_utils.py",
      "upstream_paths": [
        "terminal_backends/path_utils.py"
      ],
      "license": "MIT",
      "feature_flag": "none (always on; terminal execution itself flag-gated default off)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Direct port, unmodified except MIT header: collision-safe sandbox/workspace directory naming.",
      "wired_into": [
        "src/computer/terminal/workspace.py"
      ],
      "wiring_status": "wired default-on",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "adapted port (see modifications)"
    },
    {
      "jarvis_path": "src/dual_engine/data_retention.py",
      "jarvis_paths": [
        "src/dual_engine/data_retention.py",
        "sidecar/src/data-retention.ts",
        "src/data_retention.py"
      ],
      "upstream_paths": [
        "tools/memory_tool.py",
        "tools/memory_tool_store.py"
      ],
      "license": "MIT",
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, daily cleanup job raises and retries, nothing deleted)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Dual-engine sixteenth batch A (2026-12-19): retention judgement (environment settings validation with exact messages, four cutoff values, brief file/run expiry classification) true-ported to TypeScript sole authority sidecar/src/data-retention.ts (IPC data.retention, Space envelope guard with global_legacy bucket for the global daily cleanup, fail-closed no fallback, nothing deleted when the core is down); Python src/data_retention.py judgement deleted, adapter only over src/dual_engine/data_retention.py (env/path shape extraction, SQLite deletes, file deletes, daily schedule stay Python). Bounded-memory retention judgement form after tools/memory_tool.py and tools/memory_tool_store.py; JARVIS criteria preserved verbatim (320-case differential parity vs deleted Python, 0 mismatches).",
      "wired_into": [
        "src/data_retention.py"
      ],
      "wiring_status": "wired default on: daily data-retention settings/cutoff/brief-expiry judgement",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/data-retention.ts) + Python adapter; bounded-memory retention judgement form, no verbatim copy"
    },
    {
      "jarvis_path": "src/integrations/hermes/session_lifecycle.py",
      "upstream_paths": [
        "agent/runtime_session_lifecycle.py",
        "agent/runtime_session_store.py",
        "agent/session_persistence.py"
      ],
      "license": "MIT",
      "feature_flag": "JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED (default on; explicit 0/false/no/off rolls back gateway lifecycle wiring: ended-session send refusal + activity touch; title single-authority convergence does not roll back to dual-write)",
      "dependencies_introduced": [],
      "vendored_or_third_party": [],
      "modifications": "Core fusion batch3 shard D 2026-12-19: upstream lifecycle model/semantics ported as pure core (create/source/parent, title+title_source user/derived/llm, auto-title never overwrites user, next-title lineage, bounded activity label, terminal end_session, lifecycle statuses, safe session filename component). Worker-RPC facade (runtime_session_store, explicitly not a complete SessionDB substitute) and AIAgent flush mixin (session_persistence) NOT transplanted: Jarvis is single-process, transplanting would create a second session truth. Persistence authority is chat_sessions in src/ai/conversation_store.py (new lifecycle columns, title dual-write to conversation_session_titles deleted, legacy table import-only); gateway/chat binds request Space write-once, cross-Space lifecycle ops fail closed, ended sessions refuse sends before generation/billing.",
      "wired_into": [
        "src/ai/conversation_store.py",
        "src/gateway/chat.py"
      ],
      "wiring_status": "wired default-on: register/create binds Space + touches activity, rename records title_source=user, chat/stream/presave refuse ended sessions (409 session_ended), sessions list returns additive lifecycle map. Frontend does not consume lifecycle fields yet (registered, not claimed).",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "notice_file": null,
      "port_type": "behaviour port (re-implemented for Jarvis; no upstream code copied verbatim)"
    },
    {
      "component_name": "delegation_admission",
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, register raises DelegationRejected, no fabricated admission verdict)",
      "jarvis_path": "src/dual_engine/delegation_registry.py",
      "jarvis_paths": [
        "src/dual_engine/delegation_registry.py",
        "sidecar/src/delegation-registry.ts",
        "src/ai/delegation_registry.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "modifications": "Dual-engine eighty-first batch A (2026-12-20): delegation admission judgement (missing parent/child attribution, parent/child Space mismatch even when the declared Space is empty, declared-Space mismatch checked parent before child, Space derivation declared -> parent -> child -> unbound bucket, cycle, depth cap, spawn pause last) true-ported to TypeScript sole authority sidecar/src/delegation-registry.ts (IPC delegation.registry, global_legacy Space envelope guard, fail-closed no fallback); Python src/ai/delegation_registry.py judgement deleted, adapter only over src/dual_engine/delegation_registry.py (active/recent tables, the lock, the chain contextvar, ids, goal/task text, timestamps and error-message rendering stay Python single truth; only typed facts -- presence booleans, Space equality booleans, cycle booleans, chain length, depth cap and the spawn-paused flag -- cross IPC, never an agent id, a Space id, the goal, the task id or credential). Registry model after agent/subagents/registry.py + agent/delegation_registry.py; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/delegation-registry.ts) + Python adapter; registry model, no verbatim copy",
      "upstream_paths": [
        "agent/subagents/registry.py",
        "agent/delegation_registry.py"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/delegation_registry.py"
      ],
      "wiring_status": "wired default on: delegation registry"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (always on; scanner failure fails closed, dangerous hard-block even when confirmed, caution requires confirm_permissions)",
      "jarvis_path": "src/integrations/hermes/skills_guard.py",
      "jarvis_paths": [
        "src/integrations/hermes/skills_guard.py",
        "src/integrations/hermes/skills_guard_credentials.py",
        "src/integrations/hermes/threat_patterns.py",
        "src/gateway/skill_packages.py",
        "src/gateway/skills.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/hermes/LICENSE.txt (verbatim upstream LICENSE, md5 c7de7da4ec9c9467918a90ba7d616e98)",
      "modifications": "Tier1-E (2026-12-22): tools/skills_guard.py + tools/skills_guard_credentials.py + approval/threat_patterns.py ported with relative imports; provider-key env names adapted to Jarvis model-key names; gateway enforces community trust for imported packages (declared source_tier never trusted), dangerous hard-block, caution requires confirm_permissions, scanner failure fail-closed. Wired into skill preview/install/upgrade/chat/local/share gates via src/gateway/skill_packages.py and src/gateway/skills.py. credential-check-c (2026-12-27): provider-key literal judgement (concatenated/parenthesized/triple-quoted/keyword/escaped names) and scan-shape judgement delegate to src.common.credential_value; garbage shapes fail closed.",
      "notice_file": null,
      "port_type": "Python direct port with Jarvis trust-policy adaptation",
      "upstream_paths": [
        "tools/skills_guard.py",
        "tools/skills_guard_credentials.py",
        "approval/threat_patterns.py"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/skill_packages.py"
      ],
      "wiring_status": "wired default on: skill install guard"
    }
  ]
}
````

#### `src/integrations/hermes/LICENSE.txt` (md5 `c7de7da4ec9c9467918a90ba7d616e98`, 1540 bytes, verbatim)

````text
MIT License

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

Third-Party Credentials and Fork Notice

Open-source forks and redistributions of Hermes Agent need their own Google
Cloud OAuth client and must not reuse Nous Research's Google Cloud OAuth Client
ID. A fork's or redistribution's own OAuth client will not get Connect with
Gemini access unless it is approved by Google. The MIT License above applies to
the software source code and does not grant permission to reuse Nous Research's
registered client credentials.
````

## OpenClaw
移植包：`src/integrations/openclaw/`

#### `src/integrations/openclaw/THIRD_PARTY_NOTICES.md` (md5 `8707b978a7494c2039dc49ccafeabb7d`, 8390 bytes, verbatim)

````markdown
# Third-party notices — OpenClaw design ports (F line)

This package contains a design / contract port (behaviour
re-implemented for Jarvis from the F-line preparation documents; no
upstream code copied verbatim, no upstream code executed, upstream
source not checked out beyond root-level plain-text license reading)
of:

- Project: OpenClaw (openclaw/openclaw)
- Upstream basis registered in preparation docs: multi-channel
  inbound/outbound abstraction, session routing and session lock
  (channel_envelope.py)
- Upstream THIRD_PARTY_NOTICES.md exists at the repository root and
  registers incorporated/adapted code; none of that code is included
  in this package. Before any redistribution that incorporates
  upstream code, that file must be reviewed item by item and
  retained.
- Trademark: MIT grants no trademark rights. The OpenClaw name is
  used only for source attribution, not as a Jarvis brand; no logo,
  mascot, or brand font is used.

## MIT License

Copyright (c) 2026 OpenClaw Foundation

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

## Modification record

- channel_envelope.py: unified channel message shape re-implemented
  as in-memory Jarvis routing/dedupe/receipt bookkeeping — routing
  keys channel_id + channel_account_id + external_message_id,
  external sender as routing key only (no auto-create, no widened
  authorization), employee_id + session_id + request_id lock,
  external_message_id idempotent dedupe, delivery receipts where
  submitted is not delivered and no receipt means unknown. No real
  channel, no network, no Runtime wiring, no second scheduler.
  Flag JARVIS_OPENCLAW_CHANNEL_ENABLED, default OFF.
- Dependencies introduced: none (Python standard library only).
- Vendored / third_party components introduced: none.

## Code-level true port (feature/f-true-port, 2026-12-16)

- balanced_json.py: code-level rewrite (TypeScript -> Python) of
  packages/normalization-core/src/balanced-json.ts @ 66c4daa, read as
  plain text only (not checked out, not executed, not imported). The
  source file carries no copyright header; the upstream root
  THIRD_PARTY_NOTICES.md was checked and does not mention
  balanced-json or normalization-core. Stack scan, quoted-string /
  escape handling, skip_quoted_openers mode, opener restriction, and
  index contract carried over item by item. Flag
  JARVIS_OPENCLAW_BALANCED_JSON_ENABLED, default OFF; not wired into
  any channel, parser, or Runtime path.
- LICENSE.txt: verbatim copy of the upstream root MIT LICENSE
  (true copy, license text only), also reproduced above.

## Code-level true port batch 2 (feature/f-true2-port, 2026-12-16)

- utf16_slice.py: code-level rewrite (TypeScript -> Python) of
  packages/normalization-core/src/utf16-slice.ts @ 66c4daa, read as
  plain text only (not checked out, not executed, not imported). The
  source file carries no copyright header; the upstream root
  THIRD_PARTY_NOTICES.md does not mention utf16-slice or
  normalization-core. Surrogate-pair boundary rules, negative-index
  handling, and truncation semantics carried over item by item on
  UTF-16 code units (utf-16-le/surrogatepass) to keep the JS index
  contract exact. Flag JARVIS_OPENCLAW_UTF16_SLICE_ENABLED, default
  OFF; not wired into any channel, parser, or Runtime path.
- LICENSE.txt: verbatim copy of the upstream root MIT LICENSE
  (true copy, license text only; md5 re-verified against upstream
  this batch).

## Wiring (feature/f-wire)

- balanced_json.py wired into the planner LLM-output parser
  (src/ai/planner/parser.py), flag JARVIS_OPENCLAW_BALANCED_JSON_ENABLED
  still default OFF, rollback = unset it. channel_envelope and
  utf16_slice remain unwired. License/NOTICE/SBOM unchanged; no new
  dependencies.
- Soak (feature/f-soak): planner wiring walks balanced fragments to
  the first that parses as a JSON object (prose braces no longer win
  over the plan) and fails open to the regex path on any port error;
  flag still default OFF at that time.
- Channel wiring (feature/openclaw-utf16-channel-wire): utf16_slice
  wired into channels outbound truncation, channel_envelope into
  inbound dedupe; flags default OFF at that time.
- Core fusion (2026-12-19, Hughes directive): all three flags
  default ON after per-module precheck negative tests; explicit
  0/false/no/off rolls back each module. channel_envelope dedupe
  completed as a bounded LRU claim table (claim/complete/release,
  completed-only eviction) replacing the caller's whole-table
  reset; durable inbox dedupe is the restart second line.
  balanced_json candidate selection prefers plan-shaped objects.
  utf16 approval-card assembly preserves the approval-id tail.
  No new dependencies, no upstream code copied, channels
  themselves stay closed until Hughes opens them.

## Backend-five batch 3 (2026-12-19)
- src/computer/sandbox_policy.py: pure algorithms rewritten from
  src/agents/sandbox/{bind-spec,mount-plan,validate-sandbox-security,
  sanitize-env-vars}.ts @ 66c4daa (no TS copied), wired as the single
  sandbox validation layer for plugins/sandbox and Computer.
  No new dependencies; LICENSE.txt unchanged verbatim copy.

## Backend-five batch 11 (2026-12-19) — balanced_json retired

- balanced_json.py DELETED (owner-line delete-or-rewire decision,
  backend-five11 shard D): its sole consumer src/ai/planner/parser.py
  was deleted in backend-five3 as a duplicate planning surface;
  production LLM-output JSON extraction is
  src/ai/llm_support.parse_json_payload (raw_decode scan) as the sole
  authority. Ten-check (dynamic import / reflection / config /
  plugin / event / route / migration / external / worker / build)
  found zero production consumers -- only its own tests, this
  package's re-export, and compliance registration. SBOM entry
  removed in the same change; the historical records above remain
  as history. No other module, license text, or dependency changed.

## Dual-engine ninety-ninth batch A: utf16 slice core (2026-12-21)
- sidecar/src/utf16-slice.ts: UTF-16-safe slicing/truncation
  judgement after packages/normalization-core/src/utf16-slice.ts
  @ 66c4daa2e1182e05f4b58a4629e603a9e7b3ce5b (MIT; root LICENSE
  MIT, no enterprise/ee paths). IPC utf16.slice with
  global_legacy envelope guard (payload
  space_id/utf16_slice_space_id cross-space claim
  refused); registered port judgement preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ OpenClaw dual-engine utf16 slice — MIT，commit
  66c4daa2e1182e05f4b58a4629e603a9e7b3ce5b，判定移植于
  sidecar/src/utf16-slice.ts（上游
  packages/normalization-core/src/utf16-slice.ts，
  上游源码未检出未复制，根 LICENSE MIT，
  无 enterprise/ee 路径）；
  UTF-16 安全切片/截断判定（尾随高代理避让、
  负索引单位计数、代理对不劈开、floor 限额、
  超限判定、marker 预留与 rstrip，
  旧怪类型错误序）
  自 Python integrations/openclaw/utf16_slice.py 移入本核
  （Python 适配 src/dual_engine/utf16_slice.py，
  原文与 UTF-16 编解码留
  Python，仅 typed facts 进 IPC，原文不进；
  global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed
  （RuntimeError，不编造截断结果；
  渠道调用方既有 fail-open 回原文不变）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/openclaw/LICENSE.txt。
````

#### `src/integrations/openclaw/SBOM-openclaw.json` (md5 `d22f7d34fccc8262763048d70145b66e`, 5649 bytes, verbatim)

````json
{
  "modules": [
    {
      "dependencies_introduced": [],
      "feature_flag": "JARVIS_OPENCLAW_CHANNEL_ENABLED (default on; explicit 0/false/no/off rolls back)",
      "jarvis_path": "src/integrations/openclaw/channel_envelope.py",
      "license": "MIT",
      "license_file": "src/integrations/openclaw/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Design/contract port: unified channel envelope, routing-key to session mapping, bounded LRU claim dedupe (claim/complete/release, completed-only eviction), delivery receipts; default on 2026-12-19, wired into channels inbound dedupe with durable inbox second line; no real channel or network connected by this module.",
      "notice_file": null,
      "port_type": "design/contract port (re-implemented for Jarvis; no upstream code copied)",
      "upstream_paths": [
        "multi-channel inbound/outbound abstraction and session routing, as registered in F-line preparation docs"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/channels.py"
      ],
      "wiring_status": "wired: channels inbound dedupe (default on, fail-open)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "JARVIS_OPENCLAW_UTF16_SLICE_ENABLED (default on; explicit 0/false/no/off rolls back)",
      "jarvis_path": "src/integrations/openclaw/utf16_slice.py",
      "jarvis_paths": [
        "src/integrations/openclaw/utf16_slice.py",
        "sidecar/src/utf16-slice.ts",
        "src/dual_engine/utf16_slice.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/openclaw/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Dual-engine ninety-ninth batch A (2026-12-21): UTF-16-safe slicing/truncation judgement (trailing high-surrogate avoidance, negative indices counted in UTF-16 code units, surrogate pairs never split, math.floor limit, exceeds-limit check, marker reserve and Python rstrip trim, old weird-type error order) true-ported to TypeScript sole authority sidecar/src/utf16-slice.ts (IPC utf16.slice, global_legacy envelope guard, fail-closed no fallback); Python src/integrations/openclaw/utf16_slice.py judgement deleted, adapter only over src/dual_engine/utf16_slice.py (the text itself and UTF-16 encode/decode stay Python single truth; only typed facts -- per-unit surrogate class, per-codepoint unit count and Python-whitespace class, index/limit kind and value -- cross IPC, never the text). Registered port judgement preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches). Flag gate default on (2026-12-19) and channel fail-open-to-original caller behaviour unchanged.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/utf16-slice.ts) + Python adapter; registered port judgement, no verbatim copy",
      "upstream_paths": [
        "packages/normalization-core/src/utf16-slice.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/channels.py"
      ],
      "wiring_status": "wired: channels outbound truncation via TS utf16-slice core (default on, fail-open to original at caller; core unavailable raises)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (validation always on; dangerous binds refused, secret env stripped)",
      "jarvis_path": "src/computer/sandbox_policy.py",
      "license": "MIT",
      "license_file": "src/integrations/openclaw/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Pure algorithms rewritten TS->Python (no TS copied): bind-spec split incl. Windows drive-letter rule, blocked host/home paths and docker.sock, reserved container targets, mount-plan collision/overlap and allowed-roots (Space) confinement, env sanitization (secret names, strict allowlist, NUL/32KiB/base64-credential values), privileged/dangerous-capability/device/unconfined-profile/host-network rejection. No dangerouslyAllow escape hatch carried over.",
      "notice_file": null,
      "port_type": "rewrite (algorithm/constants item-by-item; no TS text copied verbatim)",
      "upstream_paths": [
        "src/agents/sandbox/bind-spec.ts",
        "src/agents/sandbox/mount-plan.ts",
        "src/agents/sandbox/validate-sandbox-security.ts",
        "src/agents/sandbox/sanitize-env-vars.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/plugins/sandbox/backends/manager.py",
        "src/plugins/sandbox/backends/base.py",
        "src/computer/__init__.py"
      ],
      "wiring_status": "wired: single validation layer imported directly by plugins/sandbox manager and backends/base validate_backend_execute (the one direct-execute gate every backend -- docker, gvisor, monty, restricted_python, subprocess -- calls, so no backend imports this module itself); re-exported by src/computer/__init__.py; Computer sandbox shares the same layer, execution backends separately registered"
    }
  ],
  "note": "Per-module SBOM registration (source of truth for the ported-upstream components). Merged into the root CycloneDX SBOM docs/compliance/sbom-cyclonedx.json by scripts/generate_sbom.py (ported-components step reads this file); do not hand-edit the generated root inventory.",
  "sbom_entry": "jarvis-f-openclaw-first-module",
  "upstream": {
    "commit": "66c4daa",
    "copyright": "Copyright (c) 2026 OpenClaw Foundation",
    "license": "MIT",
    "notice": "THIRD_PARTY_NOTICES.md present at repository root; no incorporated code included here",
    "project": "OpenClaw",
    "repository": "openclaw/openclaw",
    "trademark": "name used for source attribution only"
  }
}
````

#### `src/integrations/openclaw/LICENSE.txt` (md5 `1d9fea5de9f3e5105623d22397670584`, 1076 bytes, verbatim)

````text
MIT License

Copyright (c) 2026 OpenClaw Foundation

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
````

## OpenMausBot (milind-soni/OpenMausBot)
移植包：`src/integrations/openmausbot/`

#### `src/integrations/openmausbot/THIRD_PARTY_NOTICES.md` (md5 `ff7a850bc09f05686114f49e55ca46e2`, 10319 bytes, verbatim)

````markdown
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
````

#### `src/integrations/openmausbot/SBOM-openmausbot.json` (md5 `d8da6a43766db798048c3372297af24e`, 12841 bytes, verbatim)

````json
{
  "modules": [
    {
      "dependencies_introduced": [],
      "feature_flag": "JARVIS_OPENMAUSBOT_CREATION_DRAFT_ENABLED (default on; explicit 0/false/no/off disables)",
      "jarvis_path": "src/integrations/openmausbot/creation_draft.py",
      "license": "Apache-2.0",
      "license_file": "src/integrations/openmausbot/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Core fusion 2026-12-19: upstream BotCreationDraft template/consent/patch/export/dispose replaces the Jarvis design-port flat draft (deleted). Jarvis boundary: profile whitelist, secrets rejected recursively, autoApprove refused; memory/skills/routines staging applied at confirm (batch2 shard D: skills via existing approval chain pending, routines via existing routines backend bound to new Bot/Space, failure rolls back), confirmation gate + atomic claim retained. Wired draft/patch/confirm/discard endpoints; flag default ON.",
      "notice_file": "src/integrations/openmausbot/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "rewrite (BotCreationDraft staging core TS->Python; no TS text copied verbatim)",
      "upstream_paths": [
        "src/lib/bot-creation-draft.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/workbench.py"
      ],
      "wiring_status": "wired: workbench Bot creation draft/patch/confirm/discard endpoints (flag default on)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "JARVIS_OPENMAUSBOT_ADAPTIVE_POLL_ENABLED (default on; explicit 0/false/no/off disables)",
      "jarvis_path": "src/integrations/openmausbot/adaptive_poll.py",
      "license": "Apache-2.0",
      "license_file": "src/integrations/openmausbot/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Code-level rewrite TypeScript->Python; injectable timer factory; flag gate added; enterprise/ never checked out/read/copied. Wired feature/openmaus-wire into the preview-server idle watchdog (src/ai/preview_server.py) replacing the fixed 5s poll loop; flag defaults ON, explicit off restores legacy loop.",
      "notice_file": "src/integrations/openmausbot/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "rewrite (semantics item-by-item; no TS text copied verbatim)",
      "upstream_paths": [
        "src/lib/adaptive-poll.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/preview_server.py"
      ],
      "wiring_status": "wired: preview-server idle watchdog (flag default on, explicit off restores legacy loop)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED (default on; explicit off/garbage disables)",
      "jarvis_path": "src/integrations/openmausbot/admin_scope.py",
      "license": "Apache-2.0",
      "license_file": "src/integrations/openmausbot/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Code-level rewrite TS->Python; flag gate, test reset, 60s refusal TTL + bounded latch (upstream latches forever; TTL prevents hiding approvals after admin grant); enterprise/ never read/copied.",
      "notice_file": "src/integrations/openmausbot/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "rewrite (semantics item-by-item; no TS text copied verbatim)",
      "upstream_paths": [
        "src/lib/admin-scope.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/desktop/tray_state.py"
      ],
      "wiring_status": "wired: tray approvals polling latch keyed by gateway+token (flag default on)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated activity verdict)",
      "jarvis_path": "src/integrations/openmausbot/activity.py",
      "license": "Apache-2.0",
      "license_file": "src/integrations/openmausbot/LICENSE.txt (verbatim upstream LICENSE)",
      "notice_file": "src/integrations/openmausbot/NOTICE.txt (verbatim upstream NOTICE)",
      "modifications": "Dual-engine 225th batch A (2026-12-23): activity rows verdicts moved to TS sole authority sidecar/src/activity-rows-judgement.ts (IPC activity.rows, global_legacy envelope); Python judgement deleted, adapter probes in old order and extracts typed facts only, ids/timestamps/labels/summaries never cross IPC, core unavailable fails closed. ActivityRow/ActivityOutcome format and tool-label derivation in upstream format; rows built only from real avatar-engine events, Space filtering in caller. enterprise/ never read.",
      "port_type": "dual-engine TS core port (upstream judgement in sidecar; Python adapter only)",
      "upstream_paths": [
        "packages/phone-protocol/src/activity.ts",
        "server/activity.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/workbench.py"
      ],
      "wiring_status": "wired: GET /v1/workbench/bots activity injection + GET /v1/workbench/bots/{id}/activity (default on)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (default on, single Event Bus authority)",
      "jarvis_path": "src/kernels/event/__init__.py",
      "jarvis_paths": [
        "src/kernels/event/__init__.py",
        "src/gateway/events.py"
      ],
      "component_name": "event_stream",
      "license": "Apache-2.0",
      "license_file": "src/integrations/openmausbot/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Backend-five shard B 2026-12-19: stream cursor/heartbeat/backpressure/replay semantics ported TS->Python into the single JARVIS Event Bus; JARVIS layer adds company/space/agent/task attribution, space-bound fail-closed subscriptions, approval-authority delivery. Deleted duplicate workflow/event_bus.py and orphan distribution/msg_bus.py+bus_backends.py. enterprise/ never read/copied.",
      "notice_file": "src/integrations/openmausbot/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "rewrite (semantics item-by-item; no TS text copied verbatim)",
      "upstream_paths": [
        "server/host/event-stream-cursor.ts",
        "server/sse-fanout.ts",
        "server/harness/bus.ts",
        "server/routes/event-feed.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/events.py",
        "ui2-clean/index.html",
        "ui2-workbench/index.html"
      ],
      "wiring_status": "wired: /v1/events/stream SSE + frontend eventStream consumer (default on)"
    },
    {
      "component_name": "computer-sidecar-openmausbot",
      "dependencies_introduced": [],
      "feature_flag": "none (approval face always on in sidecar; safety floor bound enabled there; Python approval remains outer gate)",
      "jarvis_path": "src/dual_engine/supervisor.py",
      "jarvis_paths": [
        "sidecar/src/approval/dispatch.ts",
        "sidecar/src/approval/computer-asks.ts",
        "sidecar/src/approval/computer-ask.ts",
        "sidecar/src/security/permission-command.ts",
        "sidecar/src/approval/safety-floor.ts",
        "sidecar/src/approval/safety-floor-gate.ts",
        "src/dual_engine/computer.py",
        "sidecar/src/approval/approval.ts",
        "sidecar/src/approval/approval-dispatch.ts"
      ],
      "license": "Apache-2.0",
      "license_file": "src/integrations/openmausbot/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "True TS port in the single Node sidecar approval face (sidecar/src/approval/, converged batch 4; approval.validate IPC op): safety-floor and phone-protocol computer-ask verbatim; permission-command single copy in sidecar/src/security/ (duplicate deleted); safety-floor-gate logic verbatim with decision log injected; ComputerAsks class body verbatim with store/notify/card deps injected, zod presence schema hand-validated. enterprise/ and license-* not read, not ported.",
      "notice_file": "src/integrations/openmausbot/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "source port (TS, runs in Node sidecar)",
      "upstream_paths": [
        "server/computer-asks.ts",
        "packages/phone-protocol/src/computer-ask.ts",
        "server/drivers/permission-command.ts",
        "server/safety-floor.ts",
        "server/safety-floor-gate.ts",
        "server/lent-computers.ts",
        "server/waiting-on-person.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/computer/lease.py",
        "src/dual_engine/computer.py"
      ],
      "wiring_status": "wired: sidecar JSON-RPC approval.* / asks.* methods; answersAlone/safety-floor and always-ask/Space re-validation guard every transition request (dual engine) + converged shard E surface computer.lifecycle/approval.face on same sidecar (semantic union 2026-12-19)"
    },
    {
      "component_name": "skill-package-plan",
      "dependencies_introduced": [],
      "feature_flag": null,
      "jarvis_path": "src/dual_engine/skill_package.py",
      "jarvis_paths": [
        "src/dual_engine/skill_package.py",
        "sidecar/src/skill-package-plan.ts",
        "src/gateway/skill_install.py"
      ],
      "license": "Apache-2.0",
      "license_file": "src/integrations/openmausbot/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Dual-engine tenth batch: true TS port in the single Node sidecar (sidecar/src/skill-package-plan.ts, IPC skill.package): unsafeFileNameProblem/skillFilePathProblem/planSkillFolder limits and duplicate/clash detection; JARVIS whole-package refusal, suffix whitelist and 2000/8MiB/32MiB/depth-10/path-240 limits moved from Python skill_install.py (judgement deleted); Python extraction/streaming counters enforce TS plan limits; core unavailable fails closed 503. enterprise/ never read or used.",
      "notice_file": "src/integrations/openmausbot/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "dual-engine TS core port (upstream semantics in sidecar; Python adapter only)",
      "upstream_paths": [
        "electron/skill-folder-plan.mjs"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/skill_install.py"
      ],
      "wiring_status": "wired: skill package install staging (zip/directory/single/export plan judgement via TS core, fail-closed)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated activity verdict)",
      "jarvis_path": "src/dual_engine/activity_rows_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/activity_rows_judgement.py",
        "sidecar/src/activity-rows-judgement.ts",
        "src/integrations/openmausbot/activity.py"
      ],
      "license": "Apache-2.0",
      "license_file": "src/integrations/openmausbot/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Dual-engine 225th batch A (2026-12-23): activity rows verdicts moved to TS sole authority sidecar/src/activity-rows-judgement.ts (IPC activity.rows, global_legacy envelope); Python judgement in src/integrations/openmausbot/activity.py deleted, adapter probes in old order and extracts typed facts only, ids/timestamps/labels/summaries never cross IPC, core unavailable fails closed. Judgement returns to its upstream language (packages/phone-protocol/src/activity.ts, server/activity.ts), no enterprise/ee paths.",
      "notice_file": "src/integrations/openmausbot/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "TypeScript core port (sidecar/src/activity-rows-judgement.ts) + Python adapter",
      "upstream_paths": [
        "packages/phone-protocol/src/activity.ts",
        "server/activity.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/integrations/openmausbot/activity.py"
      ],
      "wiring_status": "wired: GET /v1/workbench/bots activity injection + GET /v1/workbench/bots/{id}/activity via TS activity-rows core (default on, fail-closed)"
    }
  ],
  "note": "Per-module SBOM registration (source of truth for the ported-upstream components). Merged into the root CycloneDX SBOM docs/compliance/sbom-cyclonedx.json by scripts/generate_sbom.py (ported-components step reads this file); do not hand-edit the generated root inventory.",
  "sbom_entry": "jarvis-f-openmausbot-first-module",
  "upstream": {
    "commit": "a6a2b8b",
    "copyright": "Copyright 2026 Milind Soni and OpenMausBot contributors",
    "license": "Apache-2.0 (enterprise/ carve-out excluded)",
    "notice": "present at repository root; attribution retained in THIRD_PARTY_NOTICES.md",
    "project": "OpenMausBot",
    "repository": "milind-soni/OpenMausBot",
    "trademark": "OpenMausBot/MausBot names and mascot are trademarks of Supamaus Software Private Limited; name used for source attribution only"
  }
}
````

#### `src/integrations/openmausbot/LICENSE.txt` (md5 `3b83ef96387f14655fc854ddc3c6bd57`, 11358 bytes, verbatim)

````text

                                 Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/

   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

   1. Definitions.

      "License" shall mean the terms and conditions for use, reproduction,
      and distribution as defined by Sections 1 through 9 of this document.

      "Licensor" shall mean the copyright owner or entity authorized by
      the copyright owner that is granting the License.

      "Legal Entity" shall mean the union of the acting entity and all
      other entities that control, are controlled by, or are under common
      control with that entity. For the purposes of this definition,
      "control" means (i) the power, direct or indirect, to cause the
      direction or management of such entity, whether by contract or
      otherwise, or (ii) ownership of fifty percent (50%) or more of the
      outstanding shares, or (iii) beneficial ownership of such entity.

      "You" (or "Your") shall mean an individual or Legal Entity
      exercising permissions granted by this License.

      "Source" form shall mean the preferred form for making modifications,
      including but not limited to software source code, documentation
      source, and configuration files.

      "Object" form shall mean any form resulting from mechanical
      transformation or translation of a Source form, including but
      not limited to compiled object code, generated documentation,
      and conversions to other media types.

      "Work" shall mean the work of authorship, whether in Source or
      Object form, made available under the License, as indicated by a
      copyright notice that is included in or attached to the work
      (an example is provided in the Appendix below).

      "Derivative Works" shall mean any work, whether in Source or Object
      form, that is based on (or derived from) the Work and for which the
      editorial revisions, annotations, elaborations, or other modifications
      represent, as a whole, an original work of authorship. For the purposes
      of this License, Derivative Works shall not include works that remain
      separable from, or merely link (or bind by name) to the interfaces of,
      the Work and Derivative Works thereof.

      "Contribution" shall mean any work of authorship, including
      the original version of the Work and any modifications or additions
      to that Work or Derivative Works thereof, that is intentionally
      submitted to Licensor for inclusion in the Work by the copyright owner
      or by an individual or Legal Entity authorized to submit on behalf of
      the copyright owner. For the purposes of this definition, "submitted"
      means any form of electronic, verbal, or written communication sent
      to the Licensor or its representatives, including but not limited to
      communication on electronic mailing lists, source code control systems,
      and issue tracking systems that are managed by, or on behalf of, the
      Licensor for the purpose of discussing and improving the Work, but
      excluding communication that is conspicuously marked or otherwise
      designated in writing by the copyright owner as "Not a Contribution."

      "Contributor" shall mean Licensor and any individual or Legal Entity
      on behalf of whom a Contribution has been received by Licensor and
      subsequently incorporated within the Work.

   2. Grant of Copyright License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      copyright license to reproduce, prepare Derivative Works of,
      publicly display, publicly perform, sublicense, and distribute the
      Work and such Derivative Works in Source or Object form.

   3. Grant of Patent License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      (except as stated in this section) patent license to make, have made,
      use, offer to sell, sell, import, and otherwise transfer the Work,
      where such license applies only to those patent claims licensable
      by such Contributor that are necessarily infringed by their
      Contribution(s) alone or by combination of their Contribution(s)
      with the Work to which such Contribution(s) was submitted. If You
      institute patent litigation against any entity (including a
      cross-claim or counterclaim in a lawsuit) alleging that the Work
      or a Contribution incorporated within the Work constitutes direct
      or contributory patent infringement, then any patent licenses
      granted to You under this License for that Work shall terminate
      as of the date such litigation is filed.

   4. Redistribution. You may reproduce and distribute copies of the
      Work or Derivative Works thereof in any medium, with or without
      modifications, and in Source or Object form, provided that You
      meet the following conditions:

      (a) You must give any other recipients of the Work or
          Derivative Works a copy of this License; and

      (b) You must cause any modified files to carry prominent notices
          stating that You changed the files; and

      (c) You must retain, in the Source form of any Derivative Works
          that You distribute, all copyright, patent, trademark, and
          attribution notices from the Source form of the Work,
          excluding those notices that do not pertain to any part of
          the Derivative Works; and

      (d) If the Work includes a "NOTICE" text file as part of its
          distribution, then any Derivative Works that You distribute must
          include a readable copy of the attribution notices contained
          within such NOTICE file, excluding those notices that do not
          pertain to any part of the Derivative Works, in at least one
          of the following places: within a NOTICE text file distributed
          as part of the Derivative Works; within the Source form or
          documentation, if provided along with the Derivative Works; or,
          within a display generated by the Derivative Works, if and
          wherever such third-party notices normally appear. The contents
          of the NOTICE file are for informational purposes only and
          do not modify the License. You may add Your own attribution
          notices within Derivative Works that You distribute, alongside
          or as an addendum to the NOTICE text from the Work, provided
          that such additional attribution notices cannot be construed
          as modifying the License.

      You may add Your own copyright statement to Your modifications and
      may provide additional or different license terms and conditions
      for use, reproduction, or distribution of Your modifications, or
      for any such Derivative Works as a whole, provided Your use,
      reproduction, and distribution of the Work otherwise complies with
      the conditions stated in this License.

   5. Submission of Contributions. Unless You explicitly state otherwise,
      any Contribution intentionally submitted for inclusion in the Work
      by You to the Licensor shall be under the terms and conditions of
      this License, without any additional terms or conditions.
      Notwithstanding the above, nothing herein shall supersede or modify
      the terms of any separate license agreement you may have executed
      with Licensor regarding such Contributions.

   6. Trademarks. This License does not grant permission to use the trade
      names, trademarks, service marks, or product names of the Licensor,
      except as required for reasonable and customary use in describing the
      origin of the Work and reproducing the content of the NOTICE file.

   7. Disclaimer of Warranty. Unless required by applicable law or
      agreed to in writing, Licensor provides the Work (and each
      Contributor provides its Contributions) on an "AS IS" BASIS,
      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
      implied, including, without limitation, any warranties or conditions
      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A
      PARTICULAR PURPOSE. You are solely responsible for determining the
      appropriateness of using or redistributing the Work and assume any
      risks associated with Your exercise of permissions under this License.

   8. Limitation of Liability. In no event and under no legal theory,
      whether in tort (including negligence), contract, or otherwise,
      unless required by applicable law (such as deliberate and grossly
      negligent acts) or agreed to in writing, shall any Contributor be
      liable to You for damages, including any direct, indirect, special,
      incidental, or consequential damages of any character arising as a
      result of this License or out of the use or inability to use the
      Work (including but not limited to damages for loss of goodwill,
      work stoppage, computer failure or malfunction, or any and all
      other commercial damages or losses), even if such Contributor
      has been advised of the possibility of such damages.

   9. Accepting Warranty or Additional Liability. While redistributing
      the Work or Derivative Works thereof, You may choose to offer,
      and charge a fee for, acceptance of support, warranty, indemnity,
      or other liability obligations and/or rights consistent with this
      License. However, in accepting such obligations, You may act only
      on Your own behalf and on Your sole responsibility, not on behalf
      of any other Contributor, and only if You agree to indemnify,
      defend, and hold each Contributor harmless for any liability
      incurred by, or claims asserted against, such Contributor by reason
      of your accepting any such warranty or additional liability.

   END OF TERMS AND CONDITIONS

   APPENDIX: How to apply the Apache License to your work.

      To apply the Apache License to your work, attach the following
      boilerplate notice, with the fields enclosed by brackets "[]"
      replaced with your own identifying information. (Don't include
      the brackets!)  The text should be enclosed in the appropriate
      comment syntax for the file format. We also recommend that a
      file or class name and description of purpose be included on the
      same "printed page" as the copyright notice for easier
      identification within third-party archives.

   Copyright [yyyy] [name of copyright owner]

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
````

#### `src/integrations/openmausbot/NOTICE.txt` (md5 `dccb5f4189c60f2cd8e9da9d1a07619e`, 9576 bytes, verbatim)

````text
OpenMausBot
Copyright 2026 Milind Soni and OpenMausBot contributors

OpenMausBot was relicensed from the MIT License to the Apache License,
Version 2.0, with the consent of all contributors whose copyright was
incorporated before the transition.

The Google Antigravity ACP integration adapts release, installation, profile,
authentication, sign-out, session setup, client name, turn-outcome,
usage-limit, and runtime temporary-folder behavior from T3 Code, Copyright 2026 T3 Tools Inc., used under the MIT License
(third_party/t3-code/LICENSE).

Selected-text citation matching adapts T3 Code's assistant citation selection,
Copyright 2026 T3 Tools Inc., used under the MIT License.

Streaming reply rendering (src/state/live-reply.ts), its Markdown block
splitting (src/lib/markdown-stream-blocks.ts), the transcript's follow and
per-visit scroll restore (src/lib/transcript-follow.ts), and the server's
per-message ids for streamed reply text (server/harness/text-items.ts) adapt
T3 Code's chat timeline, provider text-delta coalescing and ACP assistant
segments, Copyright 2026 T3 Tools Inc., used under the MIT License
(third_party/t3-code/LICENSE).

The egress gate for the bots' browser (server/browser/egress/) adapts T3 Code's
public-only SOCKS5 proxy for HTML previews and the Linux listener-ownership
scan of its preview port scanner, Copyright 2026 T3 Tools Inc., used under the
MIT License (third_party/t3-code/LICENSE).

The updatable model manifest (server/model-manifest/) adapts the model manifest
cache and schema of an MIT-licensed project, Copyright 2026 T3 Tools Inc., used
under the MIT License (third_party/t3-code/LICENSE).

The remote access diagnosis (src/lib/remote-access-diagnosis.ts) adapts the
connection diagnosis model (packages/client-runtime/src/connection/diagnosis.ts)
of an MIT-licensed project, Copyright 2026 T3 Tools Inc., used under the MIT
License (third_party/t3-code/LICENSE).

Prompt-cache keep-warm (server/cache-keepwarm.ts and
server/drivers/claude-keepwarm.ts) ports the design of Cache Tax,
https://github.com/karanb192/claude-code-mods, Copyright (c) 2026 Karan
Bansal, used under the MIT License (third_party/cache-tax/LICENSE).

Moving a Grok Bot (shared/grok-import.ts and server/grok-local.ts) adapts the
export message, reader repairs, credential refusal and desktop cache reading of
the agent-importers plugin in hermes-official-plugins,
https://github.com/NousResearch/hermes-official-plugins, Copyright (c) 2026
Nous Research, used under the MIT License: Permission is hereby granted, free
of charge, to any person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the Software without
restriction, including without limitation the rights to use, copy, modify,
merge, publish, distribute, sublicense, and/or sell copies of the Software, and
to permit persons to whom the Software is furnished to do so, subject to the
following conditions: The above copyright notice and this permission notice
shall be included in all copies or substantial portions of the Software. THE
SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED,
INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A
PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

The secure phone credential transport uses @hpke/core and @hpke/common from
hpke-js, Copyright 2023-2024 Ajitomi Daisuke, used under the MIT License.

Script Skill Burgers (server/skill-burger/script/) run in psychoscript,
Copyright (c) 2026 Anomaly, used under the MIT License
(third_party/psychoscript/psychoscript-LICENSE.txt), which parses programs with
acorn, Copyright (C) 2012-2022 by various contributors (see AUTHORS), used under the MIT License
(third_party/psychoscript/acorn-LICENSE.txt).

The Android companion app bundles a prebuilt WebRTC library for Live calls
(io.github.webrtc-sdk:android), built from the WebRTC project, Copyright (c)
2011, The WebRTC project authors, used under the BSD 3-Clause License. WebRTC
includes third-party components under their own licenses, listed with the
library.

Selected provider icon paths are from Simple Icons, used under CC0 1.0.
The Cohere and Z.ai provider icon paths are from Lobe Icons, Copyright 2023 LobeHub,
used under the MIT License.

The Cursor provider mark (src/components/CursorMark.tsx) adapts the Cursor
provider icon path of T3 Code (packages/provider-cursor/src/client.ts),
Copyright 2026 T3 Tools Inc., used under the MIT License
(third_party/t3-code/LICENSE). The mark is Cursor's trademark and is shown
only to identify the Cursor provider.

The model provider catalog bundles provider and model data from models.dev,
https://github.com/anomalyco/models.dev, Copyright (c) 2025 models.dev, used
under the MIT License. Its cache and refresh logic is adapted from OpenCode,
https://github.com/anomalyco/opencode, Copyright (c) 2025 opencode, used under
the MIT License. The full license texts are in third_party/models-dev/LICENSE
and third_party/opencode/LICENSE.

The browser driver's US keyboard layout and key-event rules
(server/browser/cdp/keyboard.ts) come from Puppeteer, Copyright 2017 Google
Inc., used under the Apache License, Version 2.0 (third_party/puppeteer).

The browser driver's action semantics, error messages, limits and test cases,
its copy capture and its browser host diagnosis adapt T3 Code's server
browser (apps/server/src/preview), Copyright 2026 T3 Tools Inc., used under
the MIT License (third_party/t3-code/LICENSE).

The bots' browser service on that driver (server/browser/) adapts T3 Code's
server browser and preview tools: its session control, tab lifecycle,
viewers and screencast pacing, tool definitions and snapshot bound
(apps/server/src/preview and apps/server/src/mcp), Copyright 2026 T3 Tools
Inc., used under the MIT License (third_party/t3-code/LICENSE).

The input gate of the bots' browser desktop view
(server/browser/desktop/rfb-filter.ts) adapts the RFB client-message filter of
Hermes Agent, https://github.com/NousResearch/hermes-agent, Copyright (c) 2025
Nous Research, used under the MIT License (third_party/hermes-agent/LICENSE).

The social post previews template (skills/social-posts/posts.html) adapts the
post card markup and platform styling of MiniMock,
https://github.com/minianon/MiniMock, Copyright (c) 2026 Tushar Bhardwaj, used
under the MIT License (third_party/minimock/LICENSE). Its icon paths are from
Lucide, https://lucide.dev, Copyright Lucide Contributors, used under the ISC
License; the template carries both notices, so every copy of it keeps them.

The browser desktop viewer bundles the unmodified noVNC 1.7.0 library,
Copyright the noVNC authors, under MPL-2.0 and its accompanying licenses.
Attribution, license terms and the corresponding source location are in
public/novnc-NOTICE.txt (novnc-NOTICE.txt in the built UI).
The iOS companion app bundles a prebuilt WebRTC library for Live calls
(stasel/WebRTC), built from the WebRTC project, Copyright (c) 2011, The WebRTC
project authors, used under the BSD 3-Clause License. WebRTC includes
third-party components under their own licenses, listed with the library.

The meeting bot (server/meetings/meetbot.ts) adapts parts of the Google Meet and
Microsoft Teams page handling of Vexa, https://github.com/vexa-ai/vexa (its
meeting join, Google Meet capture and Teams capture modules): lobby, refusal
and removal wording, chat panel and message selectors, speaking indicators and
Teams' display-name rule. Copyright 2025-2026 Vexa.ai Inc. and the Vexa
contributors, used under the Apache License, Version 2.0
(third_party/vexa/LICENSE). The adapted parts were rewritten in our own code;
no Vexa file is included unmodified.

The object avatars bots can wear include the engine and avatar definitions of
Open Bot Avatar 0.3.0, with the changes its vendored README lists,
https://github.com/DominikScholz/open-bot-avatar, Copyright (c) 2026 Dominik
Scholz, used under the MIT License
(packages/phone-protocol/src/open-bot-avatar/LICENSE).

The Grok Build engine (server/drivers/grok-build/) runs Cursor's @cursor/sdk,
https://www.npmjs.com/package/@cursor/sdk, Copyright Anysphere, Inc. It is
proprietary software, not open source, used under Cursor's Terms of Service,
https://cursor.com/terms-of-service. The desktop app ships it unmodified with
its platform package; it is not covered by this project's license.

The Pointer helper (native/pointer) links WhisperKit, Copyright 2024 Argmax,
Inc., used under the MIT License (third_party/whisperkit/LICENSE), with
portions derived from swift-transformers, Copyright 2022 Hugging Face SAS, used
under the Apache License, Version 2.0 (third_party/whisperkit/NOTICES), and
FluidAudio, Copyright FluidInference, used under the Apache License, Version
2.0 (third_party/fluidaudio/LICENSE), with its fastcluster code under the
BSD 2-Clause License (third_party/fluidaudio/fastcluster-LICENSE.md). No speech
model ships with the app: on request it downloads OpenAI's Whisper models as
converted to Core ML by Argmax (MIT License) with OpenAI's tokenizer files
(Apache License, Version 2.0), and NVIDIA's Parakeet TDT 0.6B v3 as converted
to Core ML by FluidInference, used under the Creative Commons Attribution 4.0
International License and credited to NVIDIA where Settings lists it.
````

## Paperclip
移植包：`src/integrations/paperclip/`

#### `src/integrations/paperclip/THIRD_PARTY_NOTICES.md` (md5 `d0468dac2c62ed7fa0b71e53f8324443`, 236417 bytes, verbatim)

````markdown
# Third-party notices — Paperclip ports

This package contains behaviour adapted (re-implemented for Jarvis, no
upstream code copied verbatim, no upstream code executed) from:

- Project: Paperclip (paperclipai/paperclip)
- Pinned upstream commit: 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
- Upstream paths: packages/shared/src/types/budget.ts,
  packages/shared/src/validators/budget.ts,
  packages/shared/src/constants.ts (budget enums);
  task_dispatch.py (tier1-C, 2026-12-22) additionally adapts
  packages/db/src/schema/agent_wakeup_requests.ts,
  packages/db/src/schema/execution_admissions.ts,
  server/src/services/heartbeat/queue.ts,
  server/src/services/heartbeat/run-admission.ts and
  server/src/services/task-admission.ts (wake queue, atomic
  execution claim, admission/settlement, watchdog behaviour;
  companyId adapted to Jarvis space_id, approval gate added)
- Upstream NOTICE: none present at repository root at the pinned commit
  (recorded as "none"; if upstream adds one, retain it verbatim here).
- Trademark: the Paperclip name is used only for source attribution,
  not as a Jarvis brand. No Paperclip Cloud hosting, paid services, or
  proprietary paths are taken.
- Sub-licenses (not assumed repo-wide): the root MIT license above
  covers only the paths registered in SBOM-paperclip.json. Upstream
  carries separate license/notice files elsewhere (e.g.
  packages/adapters/hermes/LICENSE, packages/shared/src/cliplab/LICENSE,
  teams-catalog and skills LICENSE files, font NOTICE.md files); none
  of that content is included here, and any future port from those
  paths must be license-checked per module before registration --
  root MIT must not be assumed to cover fonts or catalog/skill content.

## MIT License

Copyright (c) 2025 Paperclip AI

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

## Modification record

- budget_policy.py: upstream budget policy / summary / incident shapes
  and validator bounds re-implemented as pure Python dataclasses;
  scopes company/agent/project become Jarvis space/agent/department
  keyed by immutable IDs (names never relationship keys), every
  policy/evaluation/incident carries space_id (upstream companyId);
  zero new dependencies; no DB schema, server routes, UI,
  adapters/plugins, or Cloud paths taken.

## Batch 2 (feature/f-hp2-port)

- account_handle.py: behaviour adapted (TypeScript-to-Python code-level
  rewrite, not a verbatim copy, no upstream code executed) from
  packages/shared/src/account-handle.ts at the same pinned commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77; upstream tests
  packages/shared/src/account-handle.test.ts (its final case references
  the validators/secret.ts schema of another module; only the semantic
  constraint is carried, that module was not ported).
- LICENSE.txt in this package is the upstream root LICENSE copied
  verbatim (md5 31cc2759948d61013f84ef7935e74560, verified against
  `git show HEAD:LICENSE`); upstream NOTICE: none at repository root.
- Dependencies introduced: none.

## Wiring

- account_handle.py wired into Model Hub account handling
  (src/model_hub/service.py: advisory public account_handle + insert
  guard), failing open on any port error (advisory field absent /
  pre-wire creation); a definite unsafe-handle verdict still fails
  closed. Legacy unsafe ids yield handle None, never renamed or
  rejected.
- Core-fusion B (2026-12-19): both modules default ON (explicit
  env 0/false/off/no rolls back). budget_policy is the single
  soft-budget evaluator: workbench advanced_config.budget_status is
  an adapter over it and gateway config_consumption.check_budget_alert
  pushes the true soft alert and creates a real approval todo on
  over-limit/unpriced usage. Hughes boundary: no hard budget cap —
  Jarvis wiring always sets hard_stop_enabled=False, work is never
  blocked or paused, and the approval todo authorizes no sensitive
  or reserved action. The former a2a read-only budget view was
  deleted. License/NOTICE unchanged; no new dependencies.
- Core-fusion batch2 B (2026-12-19): budget_policy is now the single
  budget evaluator for all surfaces (workbench soft limits with
  blocks_work=False, employee limits, src/cost/*, a2a monthly caps);
  duplicate threshold判定 in those modules deleted, adapters only.
  Jarvis adaptations added: billed_micro_usd metric (sub-cent float
  USD), evaluate_usd_budget/evaluation_view helpers. Upstream shapes
  and validator bounds for upstream metrics unchanged. Usage ledger
  gained space_id/legacy_registered_at with migration/backup/
  reconcile/rollback and global_legacy claim window. No new
  dependencies; license/NOTICE unchanged.
- Dual-engine fifth batch (2026-12-19): budget judgement moved to the
  TypeScript sole authority sidecar/src/budget-policy.ts (upstream
  packages/shared budget types/validators/constants +
  server/src/services/budgets.ts pure judgement, same pin, MIT);
  Python budget_policy.py judgement deleted (shapes/adapter only,
  fail-closed no fallback). License/NOTICE unchanged; no new
  dependencies.

## Dual-engine eleventh batch A: workflow definition core (2026-12-19)
- sidecar/src/workflow-definition.ts: validator form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; root LICENSE
  MIT, no enterprise/ee paths, no upstream root NOTICE). IPC
  workflow.definition with Space envelope guard (unbound
  principal-scoped callers travel under global_legacy, payload /
  definition / variables cross-space claim refused); JARVIS node
  types, limits and error codes preserved.
- src/workflow/definition.py: Python judgement deleted, now
  adapter over src/dual_engine/workflow_definition.py; graph query
  helpers, runtime condition evaluation and template shape stay;
  core unavailable fails closed 503, never a fabricated definition.
- LICENSE.txt unchanged verbatim copy.

## Dual-engine fourteenth batch A: bot patrol core (2026-12-19)
- sidecar/src/bot-patrol.ts: heartbeat watchdog decision form after
  packages/db/src/schema/heartbeat_run_watchdog_decisions.ts and
  doc/TASK-WATCHDOG.md
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/db and
  packages/shared package.json license=MIT, root LICENSE MIT, no
  enterprise/ee paths, no upstream root NOTICE). IPC bot.patrol
  with Space envelope guard (pump space_id is the envelope, unbound
  pumps travel under global_legacy, payload space_id/bot_space_id
  cross-space claim refused); JARVIS stall criteria and restart
  guardrail rules preserved verbatim.
- src/ai/bot_patrol.py: Python judgement deleted, now adapter over
  src/dual_engine/bot_patrol.py; persisted patrol state, pumps,
  audit and notifications stay Python; core unavailable fails
  closed (error entry, nothing restarted), never a fabricated
  verdict.
- LICENSE.txt unchanged verbatim copy.

## Dual-engine fifteenth batch A: audit reconcile core (2026-12-19)
- sidecar/src/audit-reconcile.ts: approval decision/validator form after
  packages/shared/src/validators/approval.ts and
  packages/db/src/schema/approvals.ts
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared and
  packages/db package.json license=MIT, root LICENSE MIT, no
  enterprise/ee paths, no upstream root NOTICE). IPC audit.reconcile
  with Space envelope guard (global nightly run travels under
  global_legacy, payload space_id/approval_space_id cross-space claim
  refused); JARVIS gap classification rules preserved verbatim.
- src/workflow/audit_reconciliation.py: Python judgement deleted, now
  adapter over src/dual_engine/audit_reconcile.py; store queries, event
  matching, chain verification execution and report file stay Python;
  core unavailable fails closed (nightly job raises and retries), never
  a fabricated zero-gap report.
- LICENSE.txt unchanged verbatim copy.

## Dual-engine seventeenth batch A: knowledge abstention core (2026-12-19)
- sidecar/src/knowledge-abstention.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC knowledge.abstention with
  Space envelope guard (bound Space or global_legacy bucket,
  payload space_id/knowledge_space_id cross-space claim refused);
  JARVIS abstention rules preserved verbatim.
- src/knowledge/abstention.py: Python judgement deleted, now
  adapter over src/dual_engine/knowledge_abstention.py; env shape
  extraction, embedding, search and hit assembly stay Python;
  chunk content never crosses IPC; core unavailable fails closed
  (search raises), never a fabricated verdict.
- LICENSE.txt unchanged verbatim copy.

## Dual-engine eighteenth batch A: license assessment core (2026-12-19)
- sidecar/src/license-assessment.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC license.assessment with
  Space envelope guard (global_legacy bucket, payload
  space_id/license_space_id cross-space claim refused); JARVIS
  licence rules preserved verbatim.
- src/intel/licenses.py: Python judgement deleted, now adapter over
  src/dual_engine/license_assessment.py; GitHub fetching,
  candidate/proposal assembly and persistence stay Python; public
  LICENSE text crosses IPC, never user content; core unavailable
  fails closed (scan raises), never a fabricated allowed verdict.
- LICENSE.txt unchanged verbatim copy.

## Dual-engine nineteenth batch A: version change core (2026-12-19)
- sidecar/src/version-change.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC version.change with
  Space envelope guard (global_legacy bucket, payload
  space_id/change_space_id cross-space claim refused); JARVIS
  version-change rules preserved verbatim.
- src/intel/changes.py: Python judgement deleted, now adapter over
  src/dual_engine/version_change.py; GitHub fetching,
  snapshot/change persistence and report assembly stay Python;
  version/tag/commit public metadata crosses IPC, never user
  content; core unavailable fails closed (scan raises), never a
  fabricated change verdict.
- LICENSE.txt unchanged verbatim copy.

## Dual-engine twentieth batch A: intel proposal core (2026-12-19)
- sidecar/src/intel-proposal.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC intel.proposal with
  Space envelope guard (global_legacy bucket, payload
  space_id/proposal_space_id cross-space claim refused); JARVIS
  intel-proposal rules preserved verbatim.
- src/intel/proposals.py: Python judgement deleted, now adapter over
  src/dual_engine/intel_proposal.py; GitHub fetching,
  gap analysis, proposal persistence and report assembly stay
  Python; candidate name/repo, licence conclusion and gap
  statuses public metadata crosses IPC, never user content; core
  unavailable fails closed (scan raises), never a fabricated
  proposal.
- LICENSE.txt unchanged verbatim copy.

## Dual-engine twenty-first batch A: probation gate core (2026-12-19)
- sidecar/src/probation-gate.ts: approval decision/validator form after
  packages/shared/src/validators/approval.ts and
  packages/db/src/schema/approvals.ts
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared and
  packages/db package.json license=MIT, root LICENSE MIT, no
  enterprise/ee paths, no upstream root NOTICE). IPC probation.gate
  with Space envelope guard (global_legacy bucket, payload
  space_id/probation_space_id cross-space claim refused); JARVIS
  probation rules preserved verbatim.
- src/ai/probation.py: Python judgement deleted, now adapter over
  src/dual_engine/probation_gate.py; Bot record, approval workflow
  submit/decide, pending bookkeeping, history events, audit and
  persistence stay Python; state/counters/action kind-risk
  enums/pending statuses cross IPC, never bot
  key/summary/approver/reason; core unavailable fails closed
  (nothing allowed/submitted/counted).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine twenty-second batch A: intel capability core (2026-12-19)
- sidecar/src/intel-capability.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC intel.capability with Space
  envelope guard (global_legacy bucket, payload
  space_id/capability_space_id cross-space claim refused); JARVIS
  capability-gap rules preserved verbatim (4822-case differential
  parity vs deleted Python, 0 mismatches).
- src/intel/capabilities.py: Python judgement deleted, now adapter
  over src/dual_engine/intel_capability.py; capability-map file
  reading, GitHub fetching, gap persistence and report assembly
  stay Python; candidate name/description/topics/repo and in-repo
  capability map text cross IPC, never user content or
  credentials; core unavailable fails closed (scan raises, no gap
  record fabricated).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine twenty-third batch A: vendor preset core (2026-12-19)
- sidecar/src/vendor-preset.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC vendor.preset with Space
  envelope guard (global_legacy bucket, payload
  space_id/preset_space_id cross-space claim refused); JARVIS
  vendor preset rules preserved verbatim (5300-case differential
  parity vs deleted Python, 0 mismatches).
- src/ai/vendor_presets.py: Python judgement deleted, now adapter
  over src/dual_engine/vendor_preset.py; preset tables, custom
  overlay file reading/writing and gateway endpoint stay Python;
  preset ids/labels/base_urls/model names cross IPC, an api_key
  value never does (key names only); core unavailable fails
  closed (validation raises, registration refused before any
  overlay write, no problem list fabricated).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine twenty-fourth batch A: series forecast core (2026-12-19)
- sidecar/src/series-forecast.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC forecast.series with Space
  envelope guard (global_legacy bucket, payload
  space_id/forecast_space_id cross-space claim refused); JARVIS
  series forecast rules preserved verbatim (4299-case differential
  parity vs deleted Python, 0 mismatches; exact 1% trend boundary
  follows the stated rule where the deleted numpy SVD fit rounded
  either way).
- src/common/forecast.py: Python judgement deleted including numpy
  least squares, now adapter over src/dual_engine/series_forecast.py;
  series sources stay Python; only numeric samples and step count
  cross IPC, string sample content never does; core unavailable
  fails closed (forecast raises, no projection fabricated).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine twenty-fifth batch A: descriptive stats core (2026-12-19)
- sidecar/src/descriptive-stats.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC stats.descriptive with Space
  envelope guard (global_legacy bucket, payload
  space_id/stats_space_id cross-space claim refused); JARVIS
  descriptive statistics rules preserved verbatim (3132-case
  differential parity vs deleted Python, 0 mismatches, floats
  bitwise identical).
- src/common/descriptive_stats.py: Python judgement deleted
  including numpy mean/median/std, now adapter over
  src/dual_engine/descriptive_stats.py; sample sources stay
  Python; only numeric samples and threshold cross IPC, string
  sample content never does; core unavailable fails closed
  (statistics call raises, no summary fabricated).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine twenty-sixth batch A: artifact report core (2026-12-19)
- sidecar/src/artifact-report.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC artifacts.report with Space
  envelope guard (global_legacy bucket, payload
  space_id/artifact_space_id cross-space claim refused); JARVIS
  artifact report rules preserved verbatim (2700-case differential
  parity vs deleted Python, 0 mismatches).
- src/artifacts/report.py: Python judgement deleted, now adapter
  over src/dual_engine/artifact_report.py; artifact index,
  filesystem verification, journal reading and text assembly stay
  Python; only encoded facts (integer ids with string-sort ranks,
  versions, sizes, existence and status enums) cross IPC, never a
  file path, hash value, execution id or file content; core
  unavailable fails closed (report call raises, no usage summary
  or suggestion list fabricated); suggestions never delete
  anything.

## Dual-engine twenty-seventh batch A: rate judgement core (2026-12-19)
- sidecar/src/rate-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC rate.judgement with Space
  envelope guard (global_legacy bucket, payload
  space_id/rate_space_id cross-space claim refused); JARVIS
  success-rate rules preserved verbatim (3808-case differential
  parity vs deleted Python, 0 mismatches).
- src/common/rate_judgement.py: Python judgement deleted, now
  adapter over src/dual_engine/rate_judgement.py; count sources
  (evolution benchmarks, skill approval counts, team task
  projections, routing-quality ledger) stay Python; only the two
  counts and the baseline number cross IPC, never user content
  or a credential; core unavailable fails closed (judgement call
  raises, no verdict fabricated).
## Dual-engine twenty-eighth batch A: evaluation metrics core (2026-12-19)
- sidecar/src/evaluation-metrics.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC evaluation.metrics with Space
  envelope guard (global_legacy bucket, payload
  space_id/metrics_space_id cross-space claim refused); JARVIS
  numeric evaluation-metrics rules preserved verbatim (6235-case
  differential parity vs deleted Python, 0 mismatches).
- src/evaluation/metrics.py: Python judgement deleted, now
  adapter over src/dual_engine/evaluation_metrics.py; evaluation data
  stays Python; labels/items identity-encoded to integer codes,
  only codes/counts/scores/averaging enum cross IPC, never label
  text, user content or a credential; text metrics stay Python;
  core unavailable fails closed (metrics call raises, no score
  fabricated).
## Dual-engine twenty-ninth batch A: agreement metrics core (2026-12-19)
- sidecar/src/agreement-metrics.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC evaluation.agreement with Space
  envelope guard (global_legacy bucket, payload
  space_id/agreement_space_id cross-space claim refused); JARVIS
  inter-annotator agreement rules preserved verbatim (4700-case
  differential parity vs deleted Python, 0 mismatches).
- src/evaluation/human_eval.py: Python judgement deleted, now
  adapter over src/dual_engine/agreement_metrics.py; annotation data
  stays Python; labels identity-encoded to integer codes in
  first-appearance order, only codes and numeric ratings cross IPC,
  never label text, user content or a credential; mean aggregation
  stays in the descriptive-stats core; core unavailable fails closed
  (agreement call raises, no score fabricated).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine thirtieth batch A: ops token report core (2026-12-20)
- sidecar/src/ops-token-report.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.token_report with Space
  envelope guard (global_legacy bucket, payload
  space_id/ops_space_id cross-space claim refused); JARVIS
  ops token report rules preserved verbatim (1800-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/ops_console.py: Python judgement deleted, now
  adapter over src/dual_engine/ops_token_report.py; usage rows
  stay Python; Bot/model names identity-encoded to integer codes
  and day strings to lexicographic ranks, only codes, ranks and
  numeric facts cross IPC, never a name, user content or a
  credential; core unavailable fails closed
  (report call raises, no report fabricated).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine thirty-first batch A: eval report core (2026-12-20)
- sidecar/src/evaluation-report.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC evaluation.report with Space
  envelope guard (global_legacy bucket, payload
  space_id/eval_report_space_id cross-space claim refused); JARVIS
  evaluation report rules preserved verbatim (1500-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/eval_report.py: Python judgement deleted, now
  adapter over src/dual_engine/eval_report.py; evaluation history
  stays Python; feedback text and goal ids identity-encoded to
  integer codes and timestamps to epoch facts, only codes, epochs,
  scores and flags cross IPC, never feedback text, a goal id, user
  content or a credential; core unavailable fails closed
  (report call raises, no report fabricated).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine thirty-second batch A: fleet status core (2026-12-20)
- sidecar/src/fleet-status.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC fleet.status with Space
  envelope guard (global_legacy bucket, payload
  space_id/fleet_status_space_id cross-space claim refused); JARVIS
  fleet status rules preserved verbatim (2000-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/fleet_status.py: Python judgement deleted, now
  adapter over src/dual_engine/fleet_status.py; every source store
  stays Python; bot/routine/circuit identities never cross IPC,
  only probation-state and ledger-status integer codes, flags and
  typed counts, never a name, an id, user content or a
  credential; degraded section crosses as null and counts zero in
  headline; core unavailable fails closed
  (fleet call raises, no view fabricated).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine thirty-third batch A: radar assessment core (2026-12-20)
- sidecar/src/radar-assessment.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC radar.assessment with Space
  envelope guard (signal Space / global_legacy bucket, payload
  space_id/radar_assessment_space_id cross-space claim refused);
  JARVIS radar verdict rules preserved verbatim (3100-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/opportunity_radar.py: Python judgement deleted, now
  adapter over src/dual_engine/radar_assessment.py; signal ledger,
  fingerprinting, forecast/z-score cores, finding construction and
  plan text stay Python; signal labels, Space ids, goal ids and
  file paths never cross IPC, only integer codes, interval indices
  with epoch facts, flags and the confidence number, never a name,
  an id, user content or a credential; core unavailable fails
  closed (assessment raises, scan records an error finding, no
  verdict fabricated).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine thirty-fourth batch A: cost anomaly core (2026-12-20)
- sidecar/src/cost-anomaly.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC cost.anomaly with Space
  envelope guard (global_legacy bucket, payload
  space_id/cost_anomaly_space_id cross-space claim refused);
  statistics delegated inside TS to descriptive-stats core (no
  second formula); JARVIS cost-anomaly tier rules preserved
  verbatim (2000-case differential parity vs deleted Python, 0
  mismatches).
- src/ai/cost_anomaly.py: Python judgement deleted, now adapter
  over src/dual_engine/cost_anomaly.py; usage-row aggregation,
  report construction and ops single-ledger pause stay Python;
  bot identities and day strings never cross IPC, only integer
  bot indices, daily cost series and known/unknown row counts,
  never a name, an id, user content or a credential; core
  unavailable fails closed (scan raises, probe error tier,
  scan_and_pause pauses nobody, no verdict fabricated).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine thirty-fifth batch A: sizing estimate core (2026-12-20)
- sidecar/src/sizing-estimate.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC sizing.estimate with Space
  envelope guard (global_legacy bucket, payload
  space_id/sizing_estimate_space_id cross-space claim refused);
  JARVIS sizing-estimate rules preserved verbatim (2001-case
  differential parity vs deleted Python, 0 mismatches).
- src/benchmarks/sizing.py: Python judgement deleted, now adapter
  over src/dual_engine/sizing_estimate.py; benchmark harness
  measurement and CLI surface stay Python; only numeric facts
  cross IPC, never a name, an id, user content or a credential;
  core unavailable fails closed (estimate raises, no projection
  fabricated).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine thirty-sixth batch A: l10k benchmark core (2026-12-20)
- sidecar/src/l10k-benchmark.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC l10k.benchmark with Space
  envelope guard (global_legacy bucket, payload
  space_id/l10k_benchmark_space_id cross-space claim refused);
  JARVIS l10k-benchmark rules preserved verbatim (2000-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/l10k.py: Python judgement deleted, now adapter
  over src/dual_engine/l10k_benchmark.py; registry state, id
  allocation and audit trail stay Python; only level codes,
  flags and numeric facts cross IPC, never a task name, an id,
  user content or a credential; core unavailable fails closed
  (call raises, no verdict fabricated).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine thirty-seventh batch A: planner contract core (2026-12-20)
- sidecar/src/planner-contract.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC planner.contract with Space
  envelope guard (global_legacy bucket, payload
  space_id/planner_contract_space_id cross-space claim refused);
  JARVIS planner-contract rules preserved verbatim (2000-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/planner_contract.py: Python judgement deleted, now adapter
  over src/dual_engine/planner_contract.py; decomposition, registry
  introspection and error surface stay Python; only capability ids,
  required-input key names and input presence flags cross IPC, never
  a task name, a goal id, an input value, user content or a
  credential; core unavailable fails closed (decompose raises, no
  passing verdict fabricated).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine thirty-eighth batch A: key limit core (2026-12-20)
- sidecar/src/key-limit.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC key.limit with Space
  envelope guard (global_legacy bucket, payload
  space_id/key_limit_space_id cross-space claim refused);
  JARVIS key-limit rules preserved verbatim (2000-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/key_limits.py: Python judgement deleted, now adapter
  over src/dual_engine/key_limit.py; limit store, spend ledger
  read, limit_exceeded status write + audit and detail wording
  stay Python; only status enum, allowed model ids, requested
  model id, cap/cost numbers and period days cross IPC, never a
  config id, never Key material, never user content; core
  unavailable fails closed (a Key with a limit row blocked
  KEY_LIMIT_EVALUATION_UNAVAILABLE, no allowed verdict
  fabricated).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine thirty-ninth batch A: governance dispatch core (2026-12-20)
- sidecar/src/governance-dispatch.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC governance.dispatch with
  Space envelope guard (global_legacy bucket, payload
  space_id/governance_dispatch_space_id cross-space claim refused);
  JARVIS governance-dispatch rules preserved verbatim (2000-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/governance_control.py: Python judgement deleted, now
  adapter over src/dual_engine/governance_dispatch.py; persisted
  governance state, audit chain and credential scrubbing stay
  Python; only the level string and the tool name cross IPC,
  never user content, never credentials, never a Bot key; core
  unavailable fails closed (classify/tool-category raise 503
  GovernanceError, whitelist default denies, no fabricated
  verdict).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine fortieth batch A: automation gate core (2026-12-20)
- sidecar/src/automation-gate.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC automation.gate with
  Space envelope guard (global_legacy bucket, payload
  space_id/automation_gate_space_id cross-space claim refused);
  JARVIS automation-gate rules preserved verbatim (2000-case
  differential parity vs deleted Python, 0 mismatches).
- src/automation/gate.py + src/automation/observe.py: Python
  judgement deleted, now adapters over
  src/dual_engine/automation_gate.py; config/env reading,
  identity resolution, Space membership and per-Space desktop
  switch stay Python (old short-circuit order); only env config
  values, backend names, principal presence+kind and Space
  presence+member/desktop booleans cross IPC, never a principal
  name, never a space_id; core unavailable fails closed
  (allowed=false, reason=core_unavailable, no fabricated open
  gate).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine forty-first batch A: resource steward core (2026-12-20)
- sidecar/src/resource-steward.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC resource.steward with
  Space envelope guard (global_legacy bucket, payload
  space_id/resource_steward_space_id cross-space claim refused);
  JARVIS resource-steward rules preserved verbatim (2000-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/resource_steward.py: Python judgement deleted, now the
  adapter over src/dual_engine/resource_steward.py; psutil
  sampling, activity timestamps, sample cache and hysteresis
  state storage stay Python; only cpu/mem percentages,
  owner-signal ages, hysteresis state and task-weight kind+value
  cross IPC, never a path, never a timestamp; sampling failure
  stays conservatively normal without fabricated numbers; core
  unavailable fails closed (level=strained, throttle=defer,
  reason=core_unavailable, no fabricated calm verdict).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine forty-second batch A: retention policy core (2026-12-20)
- sidecar/src/retention-policy.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC retention.policy with
  Space envelope guard (global_legacy bucket, payload
  space_id/retention_policy_space_id cross-space claim refused);
  JARVIS retention-policy rules preserved verbatim (2000-case
  differential parity vs deleted Python, 0 mismatches).
- src/kernels/retention/policy.py: Python judgement deleted, now
  the adapter over src/dual_engine/retention_policy.py; record/hold
  registries, archival target, metrics and manager hard guard stay
  Python; only policy kind, under-hold boolean, lifecycle state,
  configured mode, record class, age in days and delete horizon
  cross IPC, never a record id, hold id, timestamp or path; core
  unavailable fails closed (keep, reason=core_unavailable, no
  fabricated archive or delete verdict).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine forty-third batch A: retention planning core (2026-12-20)
- sidecar/src/retention-planning.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC retention.planning with
  Space envelope guard (global_legacy bucket, payload
  space_id/retention_planning_space_id cross-space claim refused);
  JARVIS retention-planning rules preserved verbatim (1272-case
  differential parity vs deleted Python, 0 mismatches).
- src/kernels/retention/config.py + capacity.py: Python judgement
  deleted, now adapters over src/dual_engine/retention_planning.py;
  environment read, record registry, CapacityReport state and
  warning accumulation stay Python; only operator config spec
  string, record count, average record bytes, storage limit,
  headroom ratio and warn ratio cross IPC, never a record id, hold
  id, timestamp, path or record content; core unavailable fails
  closed (parse NO_DELETE safe default, estimate raises,
  check_thresholds warns core_unavailable, no fabricated delete
  horizon or capacity number).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine forty-fourth batch A: avatar presentation core (2026-12-20)
- sidecar/src/avatar-presentation.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC avatar.presentation with
  Space envelope guard (global_legacy bucket, payload
  space_id/avatar_presentation_space_id cross-space claim refused);
  JARVIS avatar-presentation rules preserved verbatim (4680-case
  differential parity vs deleted Python, 0 mismatches).
- src/avatar_state/presentation.py: Python judgement deleted, now
  adapter over src/dual_engine/avatar_presentation.py; avatar
  identity, state engine, STATE_LABELS_ZH label authority and
  detail values stay Python; only mascot index, state enum and
  collaborating boolean cross IPC (batched), never an avatar_id,
  bot id, waiting prompt, blocked reason or waiting-on name; core
  unavailable fails closed (call raises, no fabricated
  presentation).
- LICENSE.txt unchanged verbatim copy.

## Dual-engine forty-fifth batch A: update channel core (2026-12-20)
- sidecar/src/update-channel.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC update.channel with
  Space envelope guard (global_legacy bucket, payload
  space_id/update_channel_space_id cross-space claim refused);
  JARVIS update-channel rules preserved verbatim (4679-case
  differential parity vs deleted Python, 0 mismatches).
- src/upgrade/channels.py: Python judgement deleted, now
  adapter over src/dual_engine/update_channel.py; release
  manifest, signature verification, download and install stay
  Python; only channel value, version string and explicit
  manifest channel value cross IPC (batched), never a manifest
  URL, signature, file path or credential; core unavailable
  fails closed (call raises, no fabricated channel verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine forty-sixth batch A: update policy core (2026-12-20)
- sidecar/src/update-policy.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC update.policy with
  Space envelope guard (global_legacy bucket, payload
  space_id/update_policy_space_id cross-space claim refused);
  JARVIS update-policy rules preserved verbatim (1066-case
  differential parity vs deleted Python, 0 mismatches).
- src/upgrade/autoupdate.py: Python judgement deleted, now
  adapter over src/dual_engine/update_policy.py; release
  manifest, signature verification, download and install stay
  Python; only operator policy value, allow-unsigned value,
  check status enum, has-release and signature-verified
  booleans cross IPC, never a version string, manifest URL,
  signature, file path or credential; core unavailable
  fails closed (call raises, no fabricated policy verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine forty-seventh batch A: release record core (2026-12-20)
- sidecar/src/release-record.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC release.record with
  Space envelope guard (global_legacy bucket, payload
  space_id/release_record_space_id cross-space claim refused);
  JARVIS release-record rules preserved verbatim (16903-case
  differential parity vs deleted Python, 0 mismatches).
- src/upgrade/release_record.py: Python judgement deleted, now
  adapter over src/dual_engine/release_record.py; record,
  acceptance/eight-piece texts, strict semver parsing via
  packaging and CLI stay Python; only version strings with
  parsed triples, commit and sha256 strings, per-field empty
  booleans, change-entry count and acceptance boolean arrays
  cross IPC, never a record field value, change text, file
  path or credential; core unavailable fails closed (call
  raises, no fabricated valid record).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine forty-eighth batch A: compat matrix core (2026-12-20)
- sidecar/src/compat-matrix.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC compat.matrix with
  Space envelope guard (global_legacy bucket, payload
  space_id/compat_matrix_space_id cross-space claim refused);
  JARVIS compat-matrix rules preserved verbatim (6147-case
  differential parity vs deleted Python, 0 mismatches).
- src/upgrade/compat_matrix.py: Python judgement deleted, now
  adapter over src/dual_engine/compat_matrix.py; MATRIX table
  and markdown rendering stay Python; only surface enum values
  and note/evidence empty booleans cross IPC, never a
  component/note/evidence text, file path or credential; core
  unavailable fails closed (call raises, no fabricated valid
  matrix).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine forty-ninth batch A: support ticket core (2026-12-20)
- sidecar/src/support-ticket.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC support.ticket with
  Space envelope guard (global_legacy bucket, payload
  space_id/support_ticket_space_id cross-space claim refused);
  JARVIS support-ticket rules preserved verbatim (3121-case
  differential parity vs deleted Python, 0 mismatches).
- src/support/tickets.py: Python judgement deleted, now
  adapter over src/dual_engine/support_ticket.py; JSON store,
  ticket ids, timestamps and history assembly stay Python;
  only subject/category empty booleans, status enum values and
  created_at string-sort ranks cross IPC, never a
  subject/body/category/reporter text, ticket id, file path
  or credential; core unavailable fails closed (call raises,
  no fabricated ticket verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fiftieth batch A: plugin migration core (2026-12-20)
- sidecar/src/plugin-migration.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC plugin.migration with
  Space envelope guard (global_legacy bucket, payload
  space_id/plugin_migration_space_id cross-space claim refused);
  JARVIS plugin-migration rules preserved verbatim (4896-case
  differential parity vs deleted Python, 0 mismatches).
- src/gateway/plugin_migration.py: Python judgement deleted, now
  adapter over src/dual_engine/plugin_migration.py; AST analysis,
  inventory and conversion stay Python; only presence booleans
  cross IPC, never a plugin name, import/call/attribute name,
  source text, file path or credential; core unavailable fails
  closed (call raises, no fabricated migratability verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-first batch A: twa status core (2026-12-20)
- sidecar/src/twa-status.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC twa.status with
  Space envelope guard (global_legacy bucket, payload
  space_id/twa_status_space_id cross-space claim refused);
  JARVIS twa-status rules preserved verbatim (1527-case
  differential parity vs deleted Python, 0 mismatches).
- src/twa/status.py: Python judgement deleted, now
  adapter over src/dual_engine/twa_status.py; file reads,
  JSON parsing and user-facing texts stay Python; only
  presence/marker booleans and icon sizes/purpose cross IPC,
  never a host value, fingerprint value, package id, file
  path or keystore material; core unavailable fails
  closed (call raises, no fabricated readiness verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-second batch A: voice settings core (2026-12-20)
- sidecar/src/voice-settings.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC voice.settings with
  Space envelope guard (global_legacy bucket, payload
  space_id/voice_settings_space_id cross-space claim refused);
  JARVIS voice-settings rules preserved verbatim (24161-case
  differential parity vs deleted Python, 0 mismatches).
- src/voice/settings.py: Python judgement deleted, now
  adapter over src/dual_engine/voice_settings.py; file
  reads/writes, JSON parsing and user-facing error texts stay
  Python; only typed facts (value kind plus numeric value)
  and the raw environment string cross IPC, never a file
  path, audio, transcript or credential; core unavailable
  fails closed (call raises, no fabricated tuning verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-third batch A: goal notify core (2026-12-20)
- sidecar/src/goal-notify.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC goal.notify with
  Space envelope guard (global_legacy bucket, payload
  space_id/goal_notify_space_id cross-space claim refused);
  JARVIS goal-notify rules preserved verbatim (303072-case
  differential parity vs deleted Python, 0 mismatches).
- src/tasks/goal_notify.py: Python judgement deleted, now
  adapter over src/dual_engine/goal_notify.py; goal text,
  artifact paths, needs-artifact text scan, notification
  wording and delivery stay Python; only typed facts (value
  kinds, numeric values, system state/status enum strings
  and presence booleans) cross IPC, never a goal id, goal
  text, artifact path or credential; core unavailable
  fails closed (call raises, no fabricated notification
  verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-fourth batch A: push ledger core (2026-12-20)
- sidecar/src/push-ledger.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC push.ledger with
  Space envelope guard (global_legacy bucket, payload
  space_id/push_ledger_space_id cross-space claim refused);
  JARVIS push-ledger rules preserved verbatim (20863-case
  differential parity vs deleted Python, 0 mismatches).
- src/tasks/push_ledger.py: Python judgement deleted, now
  adapter over src/dual_engine/push_ledger.py; kind, item id,
  notification text, url, tag, account, sending, ledger file
  IO and entry assembly stay Python; only typed facts
  (presence booleans, value kinds, numeric values and the
  sender system reason string) cross IPC, never an item id,
  title, body, url, tag, account or credential; core
  unavailable fails closed (nothing sent, dedup slot not
  burned, no fabricated push verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-fifth batch A: backend-d status core (2026-12-20)
- sidecar/src/backend-d-status.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.backend_d with
  Space envelope guard (global_legacy bucket, payload
  space_id/backend_d_status_space_id cross-space claim refused);
  JARVIS backend-d-status rules preserved verbatim (91769-case
  differential parity vs deleted Python, 0 mismatches).
- src/ai/ops_console.py: Python judgement deleted, now
  adapter over src/dual_engine/backend_d_status.py; probes,
  labels, sources and user-facing detail strings stay Python;
  only typed facts (presence/ready booleans, category day
  values, alert/anomaly/unknown counts, the cost scan system
  tier string and drill pass/total counts) cross IPC, never a
  bot name, file path or credential; core unavailable fails
  closed (call raises, no fabricated status verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-sixth batch A: ops overview core (2026-12-20)
- sidecar/src/ops-overview.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.overview with
  Space envelope guard (global_legacy bucket, payload
  space_id/ops_overview_space_id cross-space claim refused);
  JARVIS ops-overview rules preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).
- src/ai/ops_console.py: Python judgement deleted, now
  adapter over src/dual_engine/ops_overview.py; data sources
  and item id/title/bot id stay Python; only typed facts
  (numeric value facts, is-today booleans, system
  outcome/event-type strings, bucket counts and
  identity-encoded id codes) cross IPC, never an item id,
  title, bot id or credential; core unavailable fails
  closed (call raises, no fabricated overview verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-seventh batch A: daily summary core (2026-12-20)
- sidecar/src/daily-summary.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.daily_summary with
  Space envelope guard (global_legacy bucket, payload
  space_id/daily_summary_space_id cross-space claim refused);
  JARVIS daily-summary rules preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).
- src/tasks/daily_summary.py: Python judgement deleted, now
  adapter over src/dual_engine/daily_summary.py; data sources,
  archive/scheduler, owner-text rendering and bot names stay
  Python; only typed facts
  (is-target-day booleans, numeric value facts,
  identity-encoded bot codes with sort ranks, system
  outcome/event-type strings) cross IPC, never a bot name,
  item id/title, audit principal or credential; core
  unavailable fails closed (call raises, no fabricated
  summary verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-eighth batch A: balance alerts core (2026-12-20)
- sidecar/src/balance-alerts.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.balance_alerts with
  Space envelope guard (global_legacy bucket, payload
  space_id/balance_alerts_space_id cross-space claim refused);
  JARVIS balance-alerts rules preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).
- src/ai/ops_console.py: Python judgement deleted, now
  adapter over src/dual_engine/balance_alerts.py; ops state
  store, usage rows and provider names stay Python; only
  typed facts (identity-encoded provider codes with sort
  ranks, numeric value facts for cost / spend cap / alert
  ratio, cost-complete truthiness boolean, auto-recharge
  flag) cross IPC, never a provider name or credential;
  core unavailable fails closed (call raises, no fabricated
  alert verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine fifty-ninth batch A: search fusion core (2026-12-20)
- sidecar/src/search-fusion.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC search.fusion with
  Space envelope guard (caller Space or global_legacy bucket,
  payload space_id/search_fusion_space_id cross-space claim
  refused); JARVIS search-fusion rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
- src/common/backend_suggest_a.py + src/knowledge/vector_store.py:
  Python judgements deleted, now adapters over
  src/dual_engine/search_fusion.py; chunk ids and document
  text stay Python; only typed facts (identity-encoded chunk
  codes with sort ranks, numeric value facts for rrf_k and
  lexical weights) cross IPC, never a chunk id, document
  text or credential; core unavailable fails closed (call
  raises, no fabricated fusion ordering).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine sixtieth batch A: evidence chain core (2026-12-20)
- sidecar/src/evidence-chain.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC evidence.chain with
  Space envelope guard (caller Space or global_legacy bucket,
  payload space_id/evidence_chain_space_id cross-space claim
  refused); JARVIS evidence-chain rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
- src/ai/evidence_chain.py: Python judgement deleted, now an
  adapter over src/dual_engine/evidence_chain.py; claim text,
  excerpts, values, topics, URLs and ids stay Python; only
  typed facts (hostname without path/query/credential,
  provider name, per-source valid/stance/excerpt-contains-
  value booleans, identity-encoded topic/value codes with
  value sort ranks) cross IPC, never claim or excerpt text
  or a credential; core unavailable fails closed (call
  raises, no fabricated evidence verdict).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine sixty-first batch A: dashboard analytics core (2026-12-20)
- sidecar/src/dashboard-analytics.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC dashboard.analytics with
  Space envelope guard (global_legacy bucket,
  payload space_id/dashboard_analytics_space_id cross-space claim
  refused); JARVIS dashboard-analytics rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
- src/gateway/dashboard.py: Python judgement deleted, now an
  adapter over src/dual_engine/dashboard_analytics.py; audit
  rows, dates and principals stay Python; only typed facts
  (bucket index per event, system event_type/outcome strings,
  breakdown key strings and numeric value facts) cross IPC,
  never an audit payload, principal id or credential; core
  unavailable fails closed (call raises, no fabricated chart
  aggregation).
- LICENSE.txt unchanged verbatim copy.
## Dual-engine sixty-second batch A: usage grouping core (2026-12-20)
- sidecar/src/usage-grouping.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC usage.grouping with
  Space envelope guard (explicit endpoint Space or
  global_legacy bucket, payload
  space_id/usage_grouping_space_id cross-space claim
  refused); JARVIS usage-grouping rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine sixty-third batch A: ledger drilldown core (2026-12-20)
- sidecar/src/ledger-drilldown.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.drilldown with
  Space envelope guard (global_legacy bucket, payload
  space_id/ledger_drilldown_space_id cross-space claim
  refused); JARVIS ledger-drilldown rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine sixty-fourth batch A: ops activity core (2026-12-20)
- sidecar/src/ops-activity.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.activity with
  Space envelope guard (global_legacy bucket, payload
  space_id/ops_activity_space_id cross-space claim
  refused); JARVIS ops-activity rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine sixty-fifth batch A: ops guard core (2026-12-20)
- sidecar/src/ops-guard.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.guard with
  Space envelope guard (global_legacy bucket, payload
  space_id/ops_guard_space_id cross-space claim
  refused); JARVIS ops-guard rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine sixty-sixth batch A: ops fleet core (2026-12-20)
- sidecar/src/ops-fleet.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ops.fleet with
  Space envelope guard (global_legacy bucket, payload
  space_id/ops_fleet_space_id cross-space claim
  refused); JARVIS ops-fleet rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine sixty-seventh batch A: rss status core (2026-12-20)
- sidecar/src/rss-status.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC rss.status with
  Space envelope guard (caller's real Space, payload
  space_id/rss_status_space_id cross-space claim
  refused); JARVIS rss-status rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine sixty-eighth batch A: connectivity status core (2026-12-20)
- sidecar/src/connectivity-status.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC connectivity.status with
  Space envelope guard (global_legacy bucket, payload
  space_id/connectivity_status_space_id cross-space claim
  refused); JARVIS connectivity-status rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine sixty-ninth batch A: reasoning params core (2026-12-20)
- sidecar/src/reasoning-params.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC reasoning.params with
  Space envelope guard (global_legacy bucket, payload
  space_id/reasoning_params_space_id cross-space claim
  refused); JARVIS reasoning-params rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventieth batch A: model pick core (2026-12-20)
- sidecar/src/model-pick.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC model.pick with
  Space envelope guard (global_legacy bucket, payload
  space_id/model_pick_space_id cross-space claim
  refused); JARVIS model-pick rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventy-first batch A: routing quality core (2026-12-20)
- sidecar/src/routing-quality.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC routing.quality with
  Space envelope guard (global_legacy bucket, payload
  space_id/routing_quality_space_id cross-space claim
  refused); JARVIS routing-quality rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventy-second batch A: verification verdict core (2026-12-20)
- sidecar/src/verification-verdict.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC verification.verdict with
  Space envelope guard (global_legacy bucket, payload
  space_id/verification_verdict_space_id cross-space claim
  refused); JARVIS verification verdict rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventy-third batch A: roster payload core (2026-12-20)
- sidecar/src/roster-payload.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC roster.payload with
  Space envelope guard (global_legacy bucket, payload
  space_id/roster_payload_space_id cross-space claim
  refused); JARVIS roster payload rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventy-fourth batch A: local model core (2026-12-20)
- sidecar/src/local-model.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC local.model with
  Space envelope guard (global_legacy bucket, payload
  space_id/local_model_space_id cross-space claim
  refused); JARVIS local model rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventy-fifth batch A: status render core (2026-12-20)
- sidecar/src/status-render.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC status.render with
  Space envelope guard (global_legacy bucket, payload
  space_id/status_render_space_id cross-space claim
  refused); JARVIS status render rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventy-sixth batch A: health judgement core (2026-12-20)
- sidecar/src/health-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC health.judgement with
  Space envelope guard (global_legacy bucket, payload
  space_id/health_judgement_space_id cross-space claim
  refused); JARVIS health judgement rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventy-seventh batch A: benchmark judgement core (2026-12-20)
- sidecar/src/benchmark-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC benchmark.judgement with
  Space envelope guard (global_legacy bucket, payload
  space_id/benchmark_judgement_space_id cross-space claim
  refused); JARVIS benchmark judgement rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine seventy-ninth batch A: knowledge gate core (2026-12-20)
- sidecar/src/knowledge-gate.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC knowledge.gate with
  Space envelope guard (global_legacy bucket, payload
  space_id/knowledge_gate_space_id cross-space claim
  refused); JARVIS knowledge gate rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine eightieth batch A: verification checklist core (2026-12-20)
- sidecar/src/verification-checklist.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC verification.checklist with
  Space envelope guard (global_legacy bucket, payload
  space_id/verification_checklist_space_id cross-space claim
  refused); JARVIS verification checklist rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
## Dual-engine eighty-second batch A: golden gate core (2026-12-20)
- sidecar/src/golden-gate.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC golden.gate with
  Space envelope guard (global_legacy bucket, payload
  space_id/golden_gate_space_id cross-space claim
  refused); JARVIS golden gate rules preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
  （Python 适配 src/dual_engine/golden_gate.py，
  黄金账本、状态提供方、形状抽取、detail/reason 文案与
  context 留 Python，
  仅 typed facts 进 IPC，detail 自由文本、分数、时间戳、
  考题名、凭证不进；
  global_legacy 信封），Python
  判定已删、核心不可用 fail-closed（门禁 unknown/blocked）
  不编造 passed/no_baseline 判定
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine eighty-third batch A: alert rule core (2026-12-20)
- sidecar/src/alert-rule.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC alert.rule with
  Space envelope guard (global_legacy bucket, payload
  space_id/alert_rule_space_id cross-space claim
  refused); JARVIS alert rule criteria preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
+ Paperclip dual-engine alert rule — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/alert-rule.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  指标告警规则判定（阈值算子真值表、未知算子不触发、
  enabled 门、批量转移：缺指标跳过不恢复、新触发派发入
  历史、持续触发只刷新、恢复/禁用/未知算子自动恢复）
  自 Python observability/alerts/models.py 移入本核
  （Python 适配 src/dual_engine/alert_rule.py，
  规则注册表、告警构造文案、store 与通知派发留 Python，
  仅 typed facts 进 IPC，规则 id/名称/指标名/文案/tags/
  receiver/凭证不进；global_legacy 信封），Python
  判定已删、核心不可用 fail-closed（不编造告警、
  不编造恢复、firing 状态不动）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine eighty-fourth batch A: deletion proof core (2026-12-20)
- sidecar/src/deletion-proof.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC deletion.proof with
  Space envelope guard (global_legacy bucket, payload
  space_id/deletion_proof_space_id cross-space claim
  refused); JARVIS deletion proof criteria preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
+ Paperclip dual-engine deletion proof — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/deletion-proof.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  删除回执判定（残留分档：残留图缺失或任一类未测为
  unknown、任一实测类为正为 present、否则 zero，
  不可恢复宣称只许 residual_zero；验证原因按固定序
  汇总：schema、摘要、Space 绑定、主体绑定、审计
  事件在位/回查/摘要/proof-id/hash；状态计数：
  回执过滤、分档计数、最近分档）
  自 Python reliability/deletion_proof.py 移入本核
  （Python 适配 src/dual_engine/deletion_proof.py，
  回执构造、规范化摘要、审计账本写/查与返回形状留
  Python，仅 typed facts 进 IPC，proof id/摘要/审计
  事件 id/hash/Space id/主体/actor/source 文本/计数/
  保留说明不进；global_legacy 信封），Python
  判定已删、核心不可用 fail-closed（不签发回执、
  验证 not-ok、状态上抛）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine eighty-fifth batch A: breach window core (2026-12-20)
- sidecar/src/breach-window.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC breach.window with
  Space envelope guard (global_legacy bucket, payload
  space_id/breach_window_space_id cross-space claim
  refused); JARVIS breach window criteria preserved verbatim
  (80000-case differential parity vs deleted Python, 0 mismatches).
+ Paperclip dual-engine breach window — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/breach-window.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  breach 通知判定（期限推导：未设期限 0.0 哨兵含
  False/-0.0 按 detected_at + 法规窗口计算，GDPR
  72 小时 / HIPAA 60 天，显式期限原样保留；窗口
  成员：未知 breach 在窗外、已知 breach 仅当
  now < notification_deadline 严格小于才在窗内）
  自 Python compliance/breach.py 移入本核
  （Python 适配 src/dual_engine/breach_window.py，
  breach 记录与 manager 表留 Python，仅 typed facts
  进 IPC，breach id/描述/数据与 PHI 类别/主体数/
  官员文本不进；global_legacy 信封），Python
  判定已删、核心不可用 fail-closed（记录构造与
  窗口查询上抛）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine eighty-sixth batch A: selfupgrade state core (2026-12-20)
- sidecar/src/selfupgrade-state.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC selfupgrade.state with
  Space envelope guard (global_legacy bucket, payload
  space_id/selfupgrade_state_space_id cross-space claim
  refused); JARVIS self-upgrade state-machine criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine selfupgrade state — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/selfupgrade-state.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  自升级状态机判定（十二合法状态/六瞬态、崩溃恢复
  瞬态计一次失败、失败计数+1 达上限 LOCKED 否则
  FAILED 且 journal 事件随判定、成功 DONE 清零、
  解锁须理由回 IDLE 清零、enter 未知状态拒绝）
  自 Python selfupgrade/state.py 移入本核
  （Python 适配 src/dual_engine/selfupgrade_state.py，
  快照落盘/历史/journal/known-good 留 Python，仅
  typed facts 进 IPC，attempt_id/last_error/detail/
  reason 文本/历史/路径不进；global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed（状态
  转移与崩溃恢复上抛）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine eighty-seventh batch A: backup retention core (2026-12-20)
- sidecar/src/backup-retention.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC backup.retention with
  Space envelope guard (global_legacy bucket, payload
  space_id/backup_retention_space_id cross-space claim
  refused); JARVIS backup retention criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine backup retention — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/backup-retention.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  备份留存判定（只判 completed/verified、按时间戳
  CPython timsort 排序含 nan、条数上限删最旧超出份、
  天数上限删严格过期份、both 取并集、未知策略不删、
  always_keep_full 保最新全量）
  自 Python backup/backup_manager.py 移入本核
  （Python 适配 src/dual_engine/backup_retention.py，
  备份注册表/元数据/文件/删除留 Python，仅
  typed facts 进 IPC，backup_id/路径/checksum/
  描述/父 id 不进；global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed（清理
  上抛、一份不删）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine eighty-eighth batch A: decision twin core (2026-12-20)
- sidecar/src/decision-twin.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC decision.twin with
  Space envelope guard (real Space or global_legacy bucket,
  payload space_id/decision_twin_space_id cross-space claim
  refused); JARVIS decision-twin criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine decision twin — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/decision-twin.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  决策孪生条目判定（add 同意门 consent is True→类别
  合法集→非空→500字上限顺序、delete 按 id 匹配删与
  删空清键、clear 计数、summary 三类计数未知类只入
  total、不可哈希存储类拒绝）
  自 Python ai/decision_twin.py 移入本核
  （Python 适配 src/dual_engine/decision_twin.py，
  记忆账本行留 Python，仅 typed facts 进 IPC，
  条目文本/id/关系内容不进；真实 Space 或
  global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed（记录/
  删除/汇总上抛、不编造）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine eighty-ninth batch A: working memory core (2026-12-20)
- sidecar/src/working-memory.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC working.memory with
  global_legacy envelope guard (payload
  space_id/working_memory_space_id cross-space claim
  refused); JARVIS working-memory criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine working memory — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/working-memory.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  工作记忆判定（优先级权重/初始激活/衰减率三表、
  容量淘汰序、衰减与 critical 保底、active 过滤
  排序与 limit 切片、激活增减封顶、promote 只升
  不降、maintenance 选择、stats 分布与取整）
  自 Python ai/memory/working_memory.py 移入本核
  （Python 适配 src/dual_engine/working_memory.py，
  条目留 Python，仅 typed facts 进 IPC，
  内容/id/标签/类型名/来源不进；global_legacy
  信封），
  Python 判定已删、核心不可用 fail-closed（判定
  操作上抛、不添加不淘汰不编造）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninetieth batch A: golden regression core (2026-12-20)
- sidecar/src/golden-regression.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC golden.regression with
  global_legacy envelope guard (payload
  space_id/golden_regression_space_id cross-space claim
  refused); JARVIS golden-regression criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine golden regression — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/golden-regression.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  黄金回归判定（考题集校验顺序、status 基线类型与
  blocked/reasons 重算、run 缺输出/评分失败/无效分/
  加权分/must-pass/回落容差/no-baseline/blocked/
  eligible、生成失败、设基线资格、provider 缺失/
  mock/空答拒绝）
  自 Python evaluation/golden_regression.py 移入本核
  （Python 适配 src/dual_engine/golden_regression.py，
  考题集/输出/评分器/账本留 Python，仅 typed facts
  进 IPC，prompt/reference/regex/输出/模型名/账本
  原文不进；global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed（构造/
  status/run/设基线上抛、不编分不编通过不编基线）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninety-first batch A: model discovery core (2026-12-20)
- sidecar/src/model-discovery.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC model.discovery with
  global_legacy envelope guard (payload
  space_id/model_discovery_space_id cross-space claim
  refused); JARVIS model-discovery criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine model discovery — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/model-discovery.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  模型列表发现判定（请求目标路径选择、鉴权头名选择、
  超时钳制、失败 reason/detail 选择含拒绝 B 类特例、
  HTTP 状态分类、响应形状与条目解析 google methods
  过滤/models/ 前缀/ollama name|model/通用 id、去重
  保序、空列表 ollama local_model_missing 分流）
  自 Python ai/model_discovery.py 移入本核
  （Python 适配 src/dual_engine/model_discovery.py，
  base_url/Key/HTTP/目标校验/归一/分类器/文案留
  Python，仅 typed facts 进 IPC，base_url/模型名/
  Key/响应原文不进；global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed（不发
  请求、返回 manual 手填失败、不编模型列表）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninety-second batch A: separation audit core (2026-12-21)
- sidecar/src/separation-audit.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC upgrade.separation with
  global_legacy envelope guard (payload
  space_id/separation_audit_space_id cross-space claim
  refused); JARVIS separation-audit criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine separation audit — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/separation-audit.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  程序/数据分离判定（数据目录与程序目录相同/包含程序
  目录不合格、数据在程序目录内仅 protected 覆盖才便携
  合格、数据在外 separated、状态/备份在程序目录内同须
  protected 覆盖、layout 只由数据项定、ok 须全项过）
  自 Python upgrade/separation.py 移入本核
  （Python 适配 src/dual_engine/separation_audit.py，
  路径解析/相对路径/protected glob 事实与文案留
  Python，仅 typed facts 进 IPC，路径/相对路径/
  protected 模式不进；global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed（ok=False/
  layout=invalid，升级 apply 门拒绝，不编造 separated）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninety-third batch A: console contract core (2026-12-21)
- sidecar/src/console-contract.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC upgrade.console_contract with
  global_legacy envelope guard (payload
  space_id/console_contract_space_id cross-space claim
  refused); JARVIS console-contract criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine console contract — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/console-contract.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  前后端契约签章判定（build_stamp 双面 present-only、
  verify 判定序、health 运行契约、installed 适用性、
  条目选择）自 Python upgrade/console_contract.py 移入本核
  （Python 适配 src/dual_engine/console_contract.py，
  文件/ZIP IO、指纹、ast 提取、签章解析与文案留
  Python，仅 typed facts 进 IPC，路径/指纹/契约版本/
  发布版本/签章原文不进；global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed
  （FrontendContractError，升级/自检拒绝，不编造一致）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninety-fourth batch A: selfmod evidence core (2026-12-21)
- sidecar/src/selfmod-evidence.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC selfmod.evidence with
  global_legacy envelope guard (payload
  space_id/selfmod_evidence_space_id cross-space claim
  refused); JARVIS selfmod-evidence criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine selfmod evidence — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/selfmod-evidence.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  自进化证据件校验判定（必填字段、schema/result/stage 枚举、
  edits、G0–G14 十五门顺序与 status/reason、test exit_code、
  test/promote 审批、rollback_command、diff/content 哈希，
  问题顺序与 checked_fields 逐字保留，畸形 approvals 崩溃点
  以回码复现）自 Python selfmod/evidence.py 移入本核
  （Python 适配 src/dual_engine/selfmod_evidence.py，
  哈希计算、build/write/read 与文案留
  Python，仅 typed facts 进 IPC，diff 原文/proposal_id/
  approver/reason/路径/时间戳不进；global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed
  （RuntimeError，G10/finalize 拒绝，不编造通过）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninety-fifth batch A: subtitle segments core (2026-12-21)
- sidecar/src/subtitle-segments.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC voice.subtitle_segments with
  global_legacy envelope guard (payload
  space_id/subtitle_segments_space_id cross-space claim
  refused); JARVIS subtitle-segments criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine subtitle segments — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/subtitle-segments.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  字幕段清洗判定（空文本段先跳过不验时间、字段转换错误序、
  0 <= start < end、(start, end) 稳定排序含 Python 元组/NaN 序、
  说话人标签号、毫秒 round 半偶含 NaN/inf 失败形）
  自 Python voice/subtitles.py 移入本核
  （Python 适配 src/dual_engine/subtitle_segments.py，
  段提取、字幕文本、pysubs2 序列化与文案留
  Python，仅 typed facts 进 IPC，字幕文本不进；
  global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed
  （RuntimeError，字幕导出拒绝，不编造字幕）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninety-sixth batch A: safe name core (2026-12-21)
- sidecar/src/safe-name.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC export.safe_name with
  global_legacy envelope guard (payload
  space_id/safe_name_space_id cross-space claim
  refused); JARVIS safe-name criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine safe name — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/safe-name.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  导出文件名安全化判定（首尾 Python 空白剥离、非允许字符
  run 折叠单连字符、首尾 .- 剥离、120 码点截断、空回
  fallback、Windows 保留名首段 guard）
  自 Python common/safe_name.py 移入本核
  （Python 适配 src/dual_engine/safe_name.py，
  文件名本身、fallback 与导出打包留
  Python，仅 typed facts 进 IPC，文件名与 fallback 不进；
  global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed
  （RuntimeError，导出拒绝，不编造文件名）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninety-seventh batch A: notify shorten core (2026-12-21)
- sidecar/src/notify-shorten.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC notify.shorten with
  global_legacy envelope guard (payload
  space_id/notify_shorten_space_id cross-space claim
  refused); JARVIS notify-shorten criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine notify shorten — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/notify-shorten.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  通知文案截断判定（Python 空白 split 折叠单空格、
  len<=limit 直回、value[:limit-1].rstrip() 加省略号、
  负/零 limit 切片怪癖、float/str limit 旧 TypeError 序）
  自 Python tasks/notify_text.py 移入本核
  （Python 适配 src/dual_engine/notify_shorten.py，
  通知原文与推送投递留
  Python，仅 typed facts 进 IPC，原文不进；
  global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed
  （RuntimeError，通知拒绝，不编造文案）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。
## Dual-engine ninety-eighth batch A: briefing speech core (2026-12-21)
- sidecar/src/briefing-speech.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC briefing.speech with
  global_legacy envelope guard (payload
  space_id/briefing_speech_space_id cross-space claim
  refused); JARVIS briefing-speech criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine briefing speech — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/briefing-speech.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  简报朗读清洗/切段判定（MD 链接只留文案、URL 删除、
  行首列表标记删除、MD 标记删除、空白折叠 strip、
  句末标点切句、max_chars 硬切/装箱、
  float/str max 旧 TypeError 序，max<1 旧无限循环守卫）
  自 Python tasks/briefing_speech.py 移入本核
  （Python 适配 src/dual_engine/briefing_speech.py，
  简报原文、TTS 合成与播报状态留
  Python，仅 typed facts 进 IPC，原文不进；
  global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed
  （RuntimeError，不编造播报文本）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。

## Dual-engine hundredth batch A: assignment select core (2026-12-21)
- sidecar/src/assignment-select.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC assignment.select with
  global_legacy envelope guard (payload
  space_id/assignment_select_space_id cross-space claim
  refused); JARVIS assignment-select criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ Paperclip dual-engine assignment select — MIT，commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77，validator 判定形移植于
  sidecar/src/assignment-select.ts（上游
  packages/shared/src/validators/*，
  上游源码未检出未复制，packages/shared package.json
  license=MIT，根 LICENSE MIT，无 enterprise/ee 路径）；
  成员派活选择判定（hidden 池过滤、预绑定保留/
  预绑定不在池拒绝不改派、required_skill 直配、
  task_type 岗位关键词直配、唯一命中直派、
  Lead chooser 阶段、信誉-负载打分与 order/id 平局序、
  本轮负载累计、失败换人判定、理由码、旧怪类型错误序）
  自 Python ai/orchestration.py 移入本核
  （Python 适配 src/dual_engine/assignment_select.py，
  任务/成员记录、Lead chooser 回调与 metadata 写回留
  Python，仅 typed facts 进 IPC，bot id 不进；
  global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed
  （RuntimeError，不编造派活）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/paperclip/LICENSE.txt。

## Dual-engine 101st batch A: aggregate result core (2026-12-21)
- sidecar/src/aggregate-result.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC orchestration.aggregate with
  global_legacy envelope guard (payload
  space_id/aggregate_result_space_id cross-space claim
  refused); JARVIS aggregate-result criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 102nd batch A: skill usage core (2026-12-21)
- sidecar/src/skill-usage.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC skill.usage with
  global_legacy envelope guard (payload
  space_id/skill_usage_space_id cross-space claim
  refused); JARVIS skill-usage criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 103rd batch A: skill manifest core (2026-12-21)
- sidecar/src/skill-manifest.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC skill.manifest with
  global_legacy envelope guard (payload
  space_id/skill_manifest_space_id cross-space claim
  refused); JARVIS skill-manifest criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 104th batch A: economy billing core (2026-12-21)
- sidecar/src/economy-billing.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC economy.billing with
  global_legacy envelope guard (payload
  space_id/economy_billing_space_id cross-space claim
  refused); JARVIS economy-billing criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 105th batch A: usage report core (2026-12-21)
- sidecar/src/usage-report.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC usage.report with
  global_legacy envelope guard (payload
  space_id/usage_report_space_id cross-space claim
  refused); JARVIS usage-report criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 106th batch A: forecast presentation core (2026-12-21)
- sidecar/src/forecast-presentation.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC forecast.presentation with
  global_legacy envelope guard (payload
  space_id/forecast_presentation_space_id cross-space claim
  refused); JARVIS forecast-presentation criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 107th batch A: scenario defaults core (2026-12-21)
- sidecar/src/scenario-defaults.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC metrics.scenario_defaults
  with global_legacy envelope guard (payload
  space_id/scenario_defaults_space_id cross-space claim
  refused); JARVIS scenario-defaults criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 108th batch A: anomaly thresholds core (2026-12-21)
- sidecar/src/anomaly-thresholds.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC metrics.anomaly_thresholds
  with global_legacy envelope guard (payload
  space_id/anomaly_thresholds_space_id cross-space claim
  refused); JARVIS anomaly-thresholds criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 109th batch A: task dimensions core (2026-12-21)
- sidecar/src/task-dimensions.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC metrics.task_dimensions
  with global_legacy envelope guard (payload
  space_id/task_dimensions_space_id cross-space claim
  refused); JARVIS task-dimensions criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 110th batch A: usage spend core (2026-12-21)
- sidecar/src/usage-spend.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC metrics.usage_spend
  with global_legacy envelope guard (payload
  space_id/usage_spend_space_id cross-space claim
  refused); JARVIS usage-spend criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 111th batch A: evaluation aggregate core (2026-12-21)
- sidecar/src/evaluation-aggregate.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC evaluation.aggregate
  with global_legacy envelope guard (payload
  space_id/evaluation_aggregate_space_id cross-space claim
  refused); JARVIS evaluation-aggregate criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches beyond 19 cases within 4 ulp from C pow vs
  correctly rounded JS power, registered deviation).

## Dual-engine 112th batch A: memory sleep core (2026-12-21)
- sidecar/src/memory-sleep.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC memory.sleep
  with global_legacy envelope guard (payload
  space_id/memory_sleep_space_id cross-space claim
  refused); JARVIS memory-sleep criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 113th batch A: death diagnosis core (2026-12-21)
- sidecar/src/death-diagnosis.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC death.diagnosis
  with global_legacy envelope guard (payload
  space_id/death_diagnosis_space_id cross-space claim
  refused); JARVIS death-diagnosis criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 114th batch A: teach draft core (2026-12-21)
- sidecar/src/teach-draft.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC teach.draft
  with global_legacy envelope guard (payload
  space_id/teach_draft_space_id cross-space claim
  refused); JARVIS teach-draft criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 115th batch A: log cluster core (2026-12-21)
- sidecar/src/log-cluster.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC log.cluster
  with real Space envelope guard (payload
  space_id/log_cluster_space_id cross-space claim
  refused); JARVIS log-cluster criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 116th batch A: contract expiry core (2026-12-21)
- sidecar/src/contract-expiry.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC contract.expiry
  with real Space envelope guard for ledger ops and
  global_legacy envelope for the cross-Space patrol poll
  (payload space_id/contract_expiry_space_id cross-space claim
  refused); JARVIS contract-expiry criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 117th batch A: inbox triage core (2026-12-21)
- sidecar/src/inbox-triage.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC inbox.triage
  under the global_legacy envelope (payload
  space_id/inbox_triage_space_id cross-space claim
  refused); JARVIS inbox-triage criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 118th batch A: ledger judgement core (2026-12-21)
- sidecar/src/ledger-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC ledger.judgement
  under the global_legacy envelope (payload
  space_id/ledger_judgement_space_id cross-space claim
  refused); JARVIS ledger-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 119th batch A: document limits core (2026-12-21)
- sidecar/src/document-limits.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC documents.limits
  under the global_legacy envelope (payload
  space_id/document_limits_space_id cross-space claim
  refused); JARVIS document-limits criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

## Dual-engine 120th batch A: MCP preset core (2026-12-21)
- sidecar/src/mcp-preset.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC mcp.presets
  under the global_legacy envelope (payload
  space_id/mcp_preset_space_id cross-space claim
  refused); JARVIS mcp-preset criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/offline-status.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC offline.status
  under the global_legacy envelope (payload
  space_id/offline_status_space_id cross-space claim
  refused); JARVIS offline-status criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/chat-nav.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC chat.nav
  under the global_legacy envelope (payload
  space_id/chat_nav_space_id cross-space claim
  refused); JARVIS chat-nav criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/owner-entries.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC owner.entries
  under the global_legacy envelope (payload
  space_id/owner_entries_space_id cross-space claim
  refused); JARVIS owner-entries criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/plugin-list.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC plugins.list
  under the global_legacy envelope (payload
  space_id/plugin_list_space_id cross-space claim
  refused); JARVIS plugin-list criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/meeting-link.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC meetings.link
  under the global_legacy envelope (payload
  space_id/meeting_link_space_id cross-space claim
  refused); JARVIS meeting-link criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/project-summary.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC projects.summary
  under the global_legacy envelope (payload
  space_id/project_summary_space_id cross-space claim
  refused); JARVIS project-summary criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/connect-apps-summary.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC connectapps.summary
  under the global_legacy envelope (payload
  space_id/connect_apps_space_id cross-space claim
  refused); JARVIS connect-apps-summary criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/employee-quality.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC employees.quality
  under the global_legacy envelope (payload
  space_id/employee_quality_space_id cross-space claim
  refused); JARVIS employee-quality criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/team-summary.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC team.summary
  under the global_legacy envelope (payload
  space_id/team_summary_space_id cross-space claim
  refused); JARVIS team-summary criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/upstream-error.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC upstream.error
  under the global_legacy envelope (payload
  space_id/upstream_error_space_id cross-space claim
  refused); JARVIS upstream-error criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/file-classify.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC file.classify
  under the global_legacy envelope (payload
  space_id/file_classify_space_id cross-space claim
  refused); JARVIS file-classify criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/model-failure-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC model.failure
  under the global_legacy envelope (payload
  space_id/model_failure_space_id cross-space claim
  refused); JARVIS model-failure-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/difficulty-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC difficulty.classify
  under the global_legacy envelope (payload
  space_id/difficulty_space_id cross-space claim
  refused); JARVIS difficulty-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/perception-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC perception.judgement
  under the global_legacy envelope (payload
  space_id/perception_space_id cross-space claim
  refused); JARVIS perception-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/rebuttal-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC rebuttal.judgement
  under the global_legacy envelope (payload
  space_id/rebuttal_space_id cross-space claim
  refused); JARVIS rebuttal-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/routine-config-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC routine.config
  under the global_legacy envelope (payload
  space_id/routine_config_space_id cross-space claim
  refused); JARVIS routine-config-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/office-layout-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC office.layout
  under the global_legacy envelope (payload
  space_id/office_layout_space_id cross-space claim
  refused); JARVIS office-layout-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/registry-field-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC registry.fields
  under the global_legacy envelope (payload
  space_id/registry_fields_space_id cross-space claim
  refused); JARVIS registry-field-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/scenario-validation-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE). IPC scenario.validation
  under the global_legacy envelope (payload
  space_id/scenario_validation_space_id cross-space claim
  refused); JARVIS scenario-validation-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/org-snapshot-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC org.snapshot
  under the global_legacy envelope (payload
  space_id/org_snapshot_space_id cross-space claim
  refused); JARVIS org-snapshot-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/seo-structure-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC seo.structure
  under the global_legacy envelope (payload
  space_id/seo_space_id cross-space claim
  refused); JARVIS seo-structure-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/org-template-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC org.template
  under the global_legacy envelope (payload
  space_id/org_template_space_id cross-space claim
  refused); JARVIS org-template-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/skill-dependency-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC skill.dependency
  under the global_legacy envelope (payload
  space_id/skill_dependency_space_id cross-space claim
  refused); JARVIS skill-dependency-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/skill-record-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC skill.record
  under the global_legacy envelope (payload
  space_id/skill_record_space_id cross-space claim
  refused); JARVIS skill-record-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/skill-draft-review-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC skill.draft_review
  under the global_legacy envelope (payload
  space_id/skill_draft_review_space_id cross-space claim
  refused); JARVIS skill-draft-review-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/knowledge-chunk-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC knowledge.chunk
  under the global_legacy envelope (payload
  space_id/knowledge_chunk_space_id cross-space claim
  refused); JARVIS knowledge-chunk-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/upgrade-file-manifest-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC upgrade.file_manifest
  under the global_legacy envelope (payload
  space_id/upgrade_file_manifest_space_id cross-space claim
  refused); JARVIS upgrade-file-manifest-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/markdown-structure-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC markdown.structure
  under the global_legacy envelope (payload
  space_id/markdown_structure_space_id cross-space claim
  refused); JARVIS markdown-structure-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/deep-research-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC research.deep
  under the global_legacy envelope (payload
  space_id/deep_research_space_id cross-space claim
  refused); JARVIS deep-research-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/cost-cli-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC cost.cli
  under the global_legacy envelope (payload
  space_id/cost_cli_space_id cross-space claim
  refused); JARVIS cost-cli-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/solution-cli-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC solution.cli
  under the global_legacy envelope (payload
  space_id/solution_cli_space_id cross-space claim
  refused); JARVIS solution-cli-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/reminders-cli-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC reminders.cli
  under the global_legacy envelope (payload
  space_id/reminders_cli_space_id cross-space claim
  refused); JARVIS reminders-cli-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/plan-steps-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC plan.steps
  under the global_legacy envelope (payload
  space_id/plan_steps_space_id cross-space claim
  refused); JARVIS plan-steps-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/radar-ingest-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC radar.ingest
  under the own-space envelope (empty space under global_legacy) (payload
  space_id/radar_ingest_space_id cross-space claim
  refused); JARVIS radar-ingest-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/org-cli-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC org.cli
  under the global_legacy envelope (payload
  space_id/org_cli_space_id cross-space claim
  refused); JARVIS org-cli-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/content-patrol-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC content.patrol
  under the global_legacy envelope (payload
  space_id/content_patrol_space_id cross-space claim
  refused); JARVIS content-patrol-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/llm-evaluation-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC evaluation.llm_eval
  under the record own-space envelope (empty space and bare score
  under global_legacy) (payload
  space_id/llm_eval_space_id cross-space claim
  refused); JARVIS llm-evaluation-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/code-graph-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC code.graph
  under the call own-space envelope (empty space
  under global_legacy) (payload
  space_id/code_graph_space_id cross-space claim
  refused); JARVIS code-graph-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/morning-briefing-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC briefing.morning
  under the global_legacy envelope (payload
  space_id/morning_briefing_space_id cross-space claim
  refused); JARVIS morning-briefing-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/daily-brief-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC brief.daily
  under the global_legacy envelope (payload
  space_id/daily_brief_space_id cross-space claim
  refused); JARVIS daily-brief-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/chaos-drill-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC chaos.drill
  under the global_legacy envelope (payload
  space_id/chaos_drill_space_id cross-space claim
  refused); JARVIS chaos-drill-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/cost-metering-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC cost.metering
  under the global_legacy envelope (payload
  space_id/cost_metering_space_id cross-space claim
  refused); JARVIS cost-metering-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/suggest-c-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC suggest.c
  under the global_legacy envelope (payload
  space_id/suggest_c_space_id cross-space claim
  refused); JARVIS suggest-c-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/github-digest-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC github.digest
  under the global_legacy envelope (payload
  space_id/github_digest_space_id cross-space claim
  refused); JARVIS github-digest-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/shell-cli-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC shell.cli
  under the global_legacy envelope (payload
  space_id/shell_cli_space_id cross-space claim
  refused); JARVIS shell-cli-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/media-image-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC media.image
  under the global_legacy envelope (payload
  space_id/media_image_space_id cross-space claim
  refused); JARVIS media-image-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/media-video-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC media.video
  under the global_legacy envelope (payload
  space_id/media_video_space_id cross-space claim
  refused); JARVIS media-video-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/pdf-render-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC pdf.render
  under the global_legacy envelope (payload
  space_id/pdf_render_space_id cross-space claim
  refused); JARVIS pdf-render-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/llm-json-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC llm.json
  under the global_legacy envelope (payload
  space_id/llm_json_space_id cross-space claim
  refused); JARVIS llm-json-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/barcode-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC barcode.decode
  under the global_legacy envelope (payload
  space_id/barcode_space_id cross-space claim
  refused); JARVIS barcode-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/intel-budget-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC intel.budget
  under the global_legacy envelope (payload
  space_id/intel_budget_space_id cross-space claim
  refused); JARVIS intel-budget-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/system-jobs-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC system.jobs
  under the global_legacy envelope (payload
  space_id/system_jobs_space_id cross-space claim
  refused); JARVIS system-jobs-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/intel-weekly-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC intel.weekly
  under the global_legacy envelope (payload
  space_id/intel_weekly_space_id cross-space claim
  refused); JARVIS intel-weekly-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/cost-anomaly-job-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC cost.anomaly_job
  under the global_legacy envelope (payload
  space_id/cost_anomaly_job_space_id cross-space claim
  refused); JARVIS cost-anomaly-job-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/tick-trigger-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC scheduler.tick_trigger
  under the global_legacy envelope (payload
  space_id/tick_trigger_space_id cross-space claim
  refused); JARVIS tick-trigger-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/task-priority-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC task.priority
  under the global_legacy envelope (payload
  space_id/task_priority_space_id cross-space claim
  refused); JARVIS task-priority-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/ocr-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ocr.judgement
  under the global_legacy envelope (payload
  space_id/ocr_space_id cross-space claim
  refused); JARVIS ocr-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/diarization-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.diarization
  under the global_legacy envelope (payload
  space_id/diarization_space_id cross-space claim
  refused); JARVIS diarization-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/audio-decode-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.audio_decode
  under the global_legacy envelope (payload
  space_id/audio_decode_space_id cross-space claim
  refused); JARVIS audio-decode-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/tts-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.tts
  under the global_legacy envelope (payload
  space_id/tts_space_id cross-space claim
  refused); JARVIS tts-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/session-lifecycle-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC session.lifecycle
  under the global_legacy envelope (payload
  space_id/session_lifecycle_space_id cross-space claim
  refused); JARVIS session-lifecycle-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/brand-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC brand.judgement
  under the global_legacy envelope (payload
  space_id/brand_space_id cross-space claim
  refused); JARVIS brand-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/skill-frontmatter-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC skill.frontmatter
  under the global_legacy envelope (payload
  space_id/skill_frontmatter_space_id cross-space claim
  refused); JARVIS skill-frontmatter-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/name-clean-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC name.clean
  under the global_legacy envelope (payload
  space_id/name_clean_space_id cross-space claim
  refused); JARVIS name-clean-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/datetime-tool-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC datetime.tool
  under the global_legacy envelope (payload
  space_id/datetime_tool_space_id cross-space claim
  refused); JARVIS datetime-tool-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/knowledge-filetype-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC knowledge.filetype
  under the global_legacy envelope (payload
  space_id/knowledge_filetype_space_id cross-space claim
  refused); JARVIS knowledge-filetype-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/memory-tool-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC memory.tool
  under the global_legacy envelope (payload
  space_id/memory_tool_space_id cross-space claim
  refused); JARVIS memory-tool-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/file-tool-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC file.tool
  under the global_legacy envelope (payload
  space_id/file_tool_space_id cross-space claim
  refused); JARVIS file-tool-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/code-runner-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC code.runner
  under the global_legacy envelope (payload
  space_id/code_runner_space_id cross-space claim
  refused); JARVIS code-runner-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/research-tool-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC research.tool
  under the global_legacy envelope (payload
  space_id/research_tool_space_id cross-space claim
  refused); JARVIS research-tool-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/builtin-wrapper-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC builtin.wrapper
  under the global_legacy envelope (payload
  space_id/builtin_wrapper_space_id cross-space claim
  refused); JARVIS builtin-wrapper-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/byte-format-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC byte.format
  under the global_legacy envelope (payload
  space_id/byte_format_space_id cross-space claim
  refused); JARVIS byte-format-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/csv-guard-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC csv.guard
  under the global_legacy envelope (payload
  space_id/csv_guard_space_id cross-space claim
  refused); JARVIS csv-guard-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/pkce-verifier-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC pkce.verifier
  under the global_legacy envelope (payload
  space_id/pkce_verifier_space_id cross-space claim
  refused); JARVIS pkce-verifier-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/multipart-form-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC multipart.form
  under the global_legacy envelope (payload
  space_id/multipart_form_space_id cross-space claim
  refused); JARVIS multipart-form-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/canary-gate-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC canary.gate
  under the global_legacy envelope (payload
  space_id/canary_gate_space_id cross-space claim
  refused); JARVIS canary-gate-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/capacity-budget-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC capacity.budget
  under the global_legacy envelope (payload
  space_id/capacity_budget_space_id cross-space claim
  refused); JARVIS capacity-budget-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/disk-full-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC disk.full
  under the global_legacy envelope (payload
  space_id/disk_full_space_id cross-space claim
  refused); JARVIS disk-full-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/semver-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC semver.judgement
  under the global_legacy envelope (payload
  space_id/semver_space_id cross-space claim
  refused); JARVIS semver-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/dr-readiness-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC dr.readiness
  under the global_legacy envelope (payload
  space_id/dr_readiness_space_id cross-space claim
  refused); JARVIS dr-readiness-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/causal-world-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC causal.world
  under the caller's real Space envelope (payload
  space_id/causal_world_space_id cross-space claim
  refused); JARVIS causal-world-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/office-scheduling-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC office.scheduling
  under the caller's real Space envelope (payload
  space_id/office_scheduling_space_id cross-space claim
  refused); JARVIS office-scheduling-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/office-meeting-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC office.meeting
  under the caller's real Space envelope (payload
  space_id/office_meeting_space_id cross-space claim
  refused); JARVIS office-meeting-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/office-doc-comments-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC office.doc_comments
  under the caller's real Space envelope (payload
  space_id/office_doc_comments_space_id cross-space claim
  refused); JARVIS office-doc-comments-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/life-study-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC life.study
  under the caller's real Space envelope (payload
  space_id/life_study_space_id cross-space claim
  refused); JARVIS life-study-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/data-anomaly-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC data.anomaly
  under the caller's real Space envelope (payload
  space_id/data_anomaly_space_id cross-space claim
  refused); JARVIS data-anomaly-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/data-report-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC data.report
  under the caller's real Space envelope (payload
  space_id/data_report_space_id cross-space claim
  refused); JARVIS data-report-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/topo-sort-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC topo.sort
  under the global_legacy envelope (payload
  space_id/topo_sort_space_id cross-space claim
  refused); JARVIS topo-sort-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/edge-readiness-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC edge.readiness
  under the global_legacy envelope (payload
  space_id/edge_readiness_space_id cross-space claim
  refused); JARVIS edge-readiness-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/collab-edit-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC collab.edit
  under the global_legacy/Space envelope (payload
  space_id/collab_space_id cross-space claim
  refused); JARVIS collab-edit-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/adapter-catalog-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC adapter.catalog
  under the global_legacy envelope (payload
  space_id/adapter_catalog_space_id cross-space claim
  refused); JARVIS adapter-catalog-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/date-shape-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC date.shape
  under the global_legacy envelope (payload
  space_id/date_shape_space_id cross-space claim
  refused); JARVIS date-shape-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/deep-research-tool-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC deep_research.tool
  under the global_legacy envelope (payload
  space_id/deep_research_tool_space_id cross-space claim
  refused); JARVIS deep-research-tool-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/plugin-tool-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC plugin.tool
  under the global_legacy envelope (payload
  space_id/plugin_tool_space_id cross-space claim
  refused); JARVIS plugin-tool-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/media-tool-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC media.tool
  under the global_legacy envelope (payload
  space_id/media_tool_space_id cross-space claim
  refused); JARVIS media-tool-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/vad-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.vad
  under the global_legacy envelope (payload
  space_id/vad_space_id cross-space claim
  refused); JARVIS vad-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/stt-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.stt
  under the global_legacy envelope (payload
  space_id/stt_space_id cross-space claim
  refused); JARVIS stt-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/voice-translate-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.translate
  under the global_legacy envelope (payload
  space_id/voice_translate_space_id cross-space claim
  refused); JARVIS voice-translate-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/reminder-settings-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC reminder.settings
  under the global_legacy envelope (payload
  space_id/reminder_settings_space_id cross-space claim
  refused); JARVIS reminder-settings-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/daily-run-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC scheduler.daily_run
  under the global_legacy envelope (payload
  space_id/daily_run_space_id cross-space claim
  refused); JARVIS daily-run-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/interval-chain-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC scheduler.interval_chain
  under the global_legacy envelope (payload
  space_id/interval_chain_space_id cross-space claim
  refused); JARVIS interval-chain-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/team-reconcile-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC team.reconcile
  under the global_legacy envelope (payload
  space_id/team_reconcile_space_id cross-space claim
  refused); JARVIS team-reconcile-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/connections-status-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC connections.status
  under the global_legacy envelope (payload
  space_id/connections_status_space_id cross-space claim
  refused); JARVIS connections-status-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/skill-library-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC skill.library
  under the global_legacy envelope (payload
  space_id/skill_library_space_id cross-space claim
  refused); JARVIS skill-library-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/market-intel-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC data.market_intel
  under the caller true Space envelope, blank claim global_legacy
  (payload space_id/market_intel_space_id cross-space claim
  refused); JARVIS market-intel-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
- sidecar/src/graph-summary-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC intel.graph_summary
  under the caller true Space envelope, invalid claim global_legacy
  (payload space_id/graph_summary_space_id cross-space claim
  refused); JARVIS graph-summary-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/image-batch-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC media.image_batch
  under the caller true Space envelope, blank claim global_legacy
  (payload space_id/image_batch_space_id cross-space claim
  refused); JARVIS image-batch-judgement criteria preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).

- sidecar/src/resumable-upload-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC upload.resumable
  under the caller true Space envelope, blank/non-text claim
  global_legacy (payload space_id/resumable_upload_space_id
  cross-space claim refused); JARVIS resumable-upload-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/text-table-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC text.table
  under the global_legacy envelope, no Space claimed
  (payload space_id/text_table_space_id cross-space claim
  refused); JARVIS text-table-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/support-draft-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC support.draft
  under the draft Space envelope (global_legacy only for the
  empty-Space refusal and ledger-shape phase; (payload space_id/
  support_draft_space_id cross-space claim
  refused); JARVIS support-draft-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/email-rules-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC email.rules
  under the global_legacy envelope (payload space_id/
  email_rules_space_id cross-space claim
  refused); JARVIS email-rules-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/opinion-monitor-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC opinion.monitor
  under the real Space envelope for space-bound calls and
  global_legacy for sentiment/analyze/surge (payload space_id/
  opinion_monitor_space_id cross-space claim
  refused); JARVIS opinion-monitor-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/contract-review-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC contract.review
  under the global_legacy envelope (payload space_id/
  contract_review_space_id cross-space claim
  refused); JARVIS contract-review-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/simultaneous-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.simultaneous
  under the global_legacy envelope (payload space_id/
  simultaneous_space_id cross-space claim
  refused); JARVIS simultaneous-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/social-queue-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC social.queue
  under the draft Space envelope (global_legacy only for the
  empty-Space refusal and ledger-shape phase; (payload space_id/
  social_queue_space_id cross-space claim
  refused); JARVIS social-queue-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/music-playlists-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC music.playlists
  under the Space envelope (global_legacy only for the empty-Space
  refusal; (payload space_id/
  music_playlists_space_id cross-space claim
  refused); JARVIS music-playlists-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/agent-cli-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC agent.cli
  under the global_legacy envelope (payload space_id/
  agent_cli_space_id cross-space claim
  refused); JARVIS agent-cli-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/memory-cli-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC memory.cli
  under the global_legacy envelope (payload space_id/
  memory_cli_space_id cross-space claim
  refused); JARVIS memory-cli-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/path-rewrite-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC backup.path_rewrite
  under the global_legacy envelope (payload space_id/
  path_rewrite_space_id cross-space claim
  refused); JARVIS path-rewrite-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/skill-binding-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC skill.binding
  under the global_legacy envelope (payload space_id/
  skill_binding_space_id cross-space claim
  refused); JARVIS skill-binding-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/rss-subscription-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC rss.subscription
  under the real Space envelope (blank Space under
  global_legacy; payload space_id/
  rss_subscription_space_id cross-space claim
  refused); JARVIS rss-subscription-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/correction-rules-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC correction.rules
  under the global_legacy envelope (no Space binding;
  payload space_id/
  correction_rules_space_id cross-space claim
  refused); JARVIS correction-rules-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/life-health-remind-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC health.remind
  under the real Space envelope (blank Space under
  global_legacy; payload space_id/
  health_remind_space_id cross-space claim
  refused); JARVIS life-health-remind-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/supplier-compare-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC supplier.compare
  under the real Space envelope (blank Space under
  global_legacy; payload space_id/
  supplier_compare_space_id cross-space claim
  refused); JARVIS supplier-compare-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/intel-report-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC intel.report
  under the global_legacy envelope (payload space_id/
  intel_report_space_id cross-space claim
  refused); JARVIS intel-report-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/model-registry-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC model.registry
  under the global_legacy envelope (payload space_id/
  model_registry_space_id cross-space claim
  refused); JARVIS model-registry-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/ai-distill-retrieval-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ai.distill_retrieval
  under the global_legacy envelope (payload space_id/
  distill_space_id cross-space claim
  refused); JARVIS ai-distill-retrieval-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/reasoning-chain-of-thought-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC reasoning.chain_of_thought
  under the global_legacy envelope (payload space_id/
  reasoning_space_id cross-space claim
  refused); JARVIS reasoning-chain-of-thought-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/reasoning-deductive-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC reasoning.deductive
  under the global_legacy envelope (payload space_id/
  reasoning_space_id cross-space claim
  refused); JARVIS reasoning-deductive-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/image-format-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC media.image_format
  under the global_legacy envelope (payload space_id/
  image_space_id cross-space claim
  refused); JARVIS image-format-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/desktop-firewall-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC desktop.firewall
  under the global_legacy envelope (payload space_id/
  firewall_space_id cross-space claim
  refused); JARVIS desktop-firewall-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/desktop-about-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC desktop.about
  under the global_legacy envelope (payload space_id/
  about_space_id cross-space claim
  refused); JARVIS desktop-about-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/audio-metadata-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC music.metadata
  under the global_legacy envelope (payload space_id/
  metadata_space_id cross-space claim
  refused); JARVIS audio-metadata-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/midi-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC music.midi
  under the global_legacy envelope (payload space_id/
  midi_space_id cross-space claim
  refused); JARVIS midi-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/ingest-job-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.ingest_job
  under the global_legacy envelope (payload space_id/
  ingest_job_space_id cross-space claim
  refused); JARVIS ingest-job-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/event-json-safe-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.event_json_safe
  under the global_legacy envelope (payload space_id/
  event_json_safe_space_id cross-space claim
  refused); JARVIS event-json-safe-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/signal-coalesce-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.signal_coalesce
  under the global_legacy envelope (payload space_id/
  signal_coalesce_space_id cross-space claim
  refused); JARVIS signal-coalesce-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/kernels-registry-lookup-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.kernels_registry_lookup
  under the global_legacy envelope (payload space_id/
  kernels_registry_lookup_space_id cross-space claim
  refused); JARVIS kernels-registry-lookup-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/kernels-init-shutdown-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.kernels_init_shutdown
  under the global_legacy envelope (payload space_id/
  kernels_init_shutdown_space_id cross-space claim
  refused); JARVIS kernels-init-shutdown-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/kernels-transition-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.kernels_transition
  under the global_legacy envelope (payload space_id/
  kernels_transition_space_id cross-space claim
  refused); JARVIS kernels-transition-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/kernels-drive-all-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.kernels_drive_all
  under the global_legacy envelope (payload space_id/
  kernels_drive_all_space_id cross-space claim
  refused); JARVIS kernels-drive-all-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/kernels-snapshot-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.kernels_snapshot
  under the global_legacy envelope (payload space_id/
  kernels_snapshot_space_id cross-space claim
  refused); JARVIS kernels-snapshot-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/kernels-lifecycle-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.kernels_lifecycle
  under the global_legacy envelope (payload space_id/
  kernels_lifecycle_space_id cross-space claim
  refused); JARVIS kernels-lifecycle-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/alerts-list-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.alerts_list
  under the global_legacy envelope (payload space_id/
  alerts_list_space_id cross-space claim
  refused); JARVIS alerts-list-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/owner-summary-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ops.owner_summary
  under the global_legacy envelope (payload space_id/
  owner_summary_space_id cross-space claim
  refused); JARVIS owner-summary-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/competitor-watch-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC data.competitor_watch
  under the real Space envelope (global_legacy only for an
  invalid Space claim or the Space-free URL gate; payload
  space_id/competitor_watch_space_id cross-space claim
  refused); JARVIS competitor-watch-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/invoice-fields-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC office.invoice_fields
  under the global_legacy envelope (payload space_id/
  invoice_fields_space_id cross-space claim
  refused); JARVIS invoice-fields-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/intel-recommend-intent-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC intel.recommend_intent
  under the real Space envelope (global_legacy only for an
  invalid Space claim; payload space_id/
  intel_recommend_intent_space_id cross-space claim
  refused); JARVIS intel-recommend-intent-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/intel-evaluate-plan-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC intel.evaluate_plan
  under the real Space envelope (global_legacy only for an
  invalid Space claim; payload space_id/
  intel_evaluate_plan_space_id cross-space claim
  refused); JARVIS intel-evaluate-plan-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/phishing-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC security.phishing
  under the global_legacy envelope, no Space claimed
  (payload space_id/phishing_space_id cross-space claim
  refused); JARVIS phishing-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/context-budget-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC context.budget
  under the global_legacy envelope, no Space claimed
  (payload space_id/context_budget_space_id cross-space claim
  refused); JARVIS context-budget-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/intel-decision-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC intel.decision
  under the caller Space envelope (invalid claim
  under global_legacy; payload
  space_id/intel_decision_space_id cross-space claim
  refused); JARVIS intel-decision-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/duration-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC duration.value
  under the global_legacy envelope (payload
  space_id/duration_value_space_id cross-space claim
  refused); JARVIS duration-value-judgement
  criteria preserved (2178-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/timbre-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC timbre.value
  under the global_legacy envelope (payload
  space_id/timbre_value_space_id cross-space claim
  refused); JARVIS timbre-value-judgement
  criteria preserved (907-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/rate-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC rate.value
  under the global_legacy envelope (payload
  space_id/rate_value_space_id cross-space claim
  refused); JARVIS rate-value-judgement
  criteria preserved (1258-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/delivery-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC delivery.value
  under the global_legacy envelope (payload
  space_id/delivery_value_space_id cross-space claim
  refused); JARVIS delivery-value-judgement
  criteria preserved (1621-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/price-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC price.value
  under the global_legacy envelope (payload
  space_id/price_value_space_id cross-space claim
  refused); JARVIS price-value-judgement
  criteria preserved (2256-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/speech-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC speech.value
  under the global_legacy envelope (payload
  space_id/speech_value_space_id cross-space claim
  refused); JARVIS speech-value-judgement
  criteria preserved (31458-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/checkpoint-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC checkpoint.value
  under the global_legacy envelope (payload
  space_id/checkpoint_value_space_id cross-space claim
  refused); JARVIS checkpoint-value-judgement
  criteria preserved (5337-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/usage-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC usage.value
  under the global_legacy envelope (payload
  space_id/usage_value_space_id cross-space claim
  refused); JARVIS usage-value-judgement
  criteria preserved (4729-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/remote-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC remote.value
  under the global_legacy envelope (payload
  space_id/remote_value_space_id cross-space claim
  refused); JARVIS remote-value-judgement
  criteria preserved (4303-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/circuit-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC circuit.value
  under the global_legacy envelope (payload
  space_id/circuit_value_space_id cross-space claim
  refused); JARVIS circuit-value-judgement
  criteria preserved (5610-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/cost-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC cost.value
  under the global_legacy envelope (payload
  space_id/cost_value_space_id cross-space claim
  refused); JARVIS cost-value-judgement
  criteria preserved (6408-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/budget-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC budget.value
  under the global_legacy envelope (payload
  space_id/budget_value_space_id cross-space claim
  refused); JARVIS budget-value-judgement
  criteria preserved (2209-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/voice-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.value
  under the global_legacy envelope (payload
  space_id/voice_value_space_id cross-space claim
  refused); JARVIS voice-value-judgement
  criteria preserved (5608-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/callback-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC callback.value
  under the global_legacy envelope (payload
  space_id/callback_value_space_id cross-space claim
  refused); JARVIS callback-value-judgement
  criteria preserved (2459-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/warning-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC warning.value
  under the global_legacy envelope (payload
  space_id/warning_value_space_id cross-space claim
  refused); JARVIS warning-value-judgement
  criteria preserved (6887-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/pitch-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC pitch.value
  under the global_legacy envelope (payload
  space_id/pitch_value_space_id cross-space claim
  refused); JARVIS pitch-value-judgement
  criteria preserved (2336-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/volume-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC volume.value
  under the global_legacy envelope (payload
  space_id/volume_value_space_id cross-space claim
  refused); JARVIS volume-value-judgement
  criteria preserved (2232-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/bool-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC bool.value
  under the global_legacy envelope (payload
  space_id/bool_value_space_id cross-space claim
  refused); JARVIS bool-value-judgement
  criteria preserved (1041-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/count-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC count.value
  under the global_legacy envelope (payload
  space_id/count_value_space_id cross-space claim
  refused); JARVIS count-value-judgement
  criteria preserved (472-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/size-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC size.value
  under the global_legacy envelope (payload
  space_id/size_value_space_id cross-space claim
  refused); JARVIS size-value-judgement
  criteria preserved (9828-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/ratio-value-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC ratio.value
  under the global_legacy envelope (payload
  space_id/ratio_value_space_id cross-space claim
  refused); JARVIS ratio-value-judgement
  criteria preserved (1848-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/money-amount-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC money.amount
  under the global_legacy envelope (payload
  space_id/money_amount_space_id cross-space claim
  refused); JARVIS money-amount-judgement
  criteria preserved (1874-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/pagination-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC list.pagination
  under the global_legacy envelope (payload
  space_id/pagination_space_id cross-space claim
  refused); JARVIS pagination-judgement
  criteria preserved (4680-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/expiry-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC security.expiry
  under the global_legacy envelope (payload
  space_id/expiry_space_id cross-space claim
  refused); JARVIS expiry-judgement
  criteria preserved (459-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/pool-bounds-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC pool.bounds
  under the global_legacy envelope (payload
  space_id/pool_bounds_space_id cross-space claim
  refused); JARVIS pool-bounds-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/error-detail-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC error.detail
  under the global_legacy envelope (payload
  space_id/error_detail_space_id cross-space claim
  refused); JARVIS error-detail-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/acl-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC security.acl
  under the global_legacy envelope (payload
  space_id/acl_space_id cross-space claim
  refused); JARVIS acl-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/totp-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC security.totp
  under the global_legacy envelope (payload
  space_id/totp_space_id cross-space claim
  refused); JARVIS totp-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/tech-api-debug-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC tech.api_debug
  under the caller Space envelope (invalid claim
  under global_legacy; payload
  space_id/api_debug_space_id cross-space claim
  refused); JARVIS tech-api-debug-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/tech-db-guard-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC tech.db_guard
  under the caller Space envelope (invalid claim
  under global_legacy; payload
  space_id/db_guard_space_id cross-space claim
  refused); JARVIS tech-db-guard-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/money-time-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC money.time
  under the global_legacy envelope (payload
  space_id/money_time_space_id cross-space claim
  refused); JARVIS money-time-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/global-legacy-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC space.legacy_claim
  under the global_legacy envelope (payload
  space_id/global_legacy_space_id cross-space claim
  refused); JARVIS global-legacy-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/upload-scan-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC security.upload_scan
  under the global_legacy envelope (payload
  space_id/upload_scan_space_id cross-space claim
  refused); JARVIS upload-scan-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/calendar-store-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC calendar.store
  under the caller account envelope (empty account
  under global_legacy; payload
  space_id/calendar_store_space_id cross-space claim
  refused); JARVIS calendar-store-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/office-esign-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC office.esign
  under the caller Space envelope (invalid claim
  under global_legacy; payload
  space_id/office_esign_space_id cross-space claim
  refused); JARVIS office-esign-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/life-household-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC life.household
  under the caller Space envelope (invalid claim
  under global_legacy; payload
  space_id/life_household_space_id cross-space claim
  refused); JARVIS life-household-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/life-shopping-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC life.shopping
  under the caller Space envelope (invalid claim
  under global_legacy; payload
  space_id/life_shopping_space_id cross-space claim
  refused); JARVIS life-shopping-judgement
  criteria preserved (300-case differential vs legacy logic,
  0 mismatches).
- sidecar/src/life-trips-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC life.trips
  under the caller Space envelope (invalid claim
  under global_legacy; payload
  space_id/life_trips_space_id cross-space claim
  refused); JARVIS life-trips-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/cost-routing-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC cost_routing.grade
  under the global_legacy envelope (payload
  space_id/cost_routing_space_id cross-space claim
  refused); JARVIS cost-routing-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/avatar-id-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC avatar_id.validate
  under the global_legacy envelope (payload
  space_id/avatar_id_space_id cross-space claim
  refused); JARVIS avatar-id-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/no-window-flags-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC desktop.no_window_flags
  under the global_legacy envelope (payload
  space_id/no_window_flags_space_id cross-space claim
  refused); JARVIS no-window-flags-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/listener-remove-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC listeners.remove
  under the global_legacy envelope (payload
  space_id/listener_remove_space_id cross-space claim
  refused); JARVIS listener-remove-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/alert-sinks-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC alerts.sinks
  under the global_legacy envelope (payload
  space_id/alert_sinks_space_id cross-space claim
  refused); JARVIS alert-sinks-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/stop-log-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC gateway.stop_log
  under the global_legacy envelope (payload
  space_id/stop_log_space_id cross-space claim
  refused); JARVIS stop-log-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/window-icon-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC window.icon
  under the global_legacy envelope (payload
  space_id/window_icon_space_id cross-space claim
  refused); JARVIS window-icon-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/tray-icons-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC tray.icons
  under the global_legacy envelope (payload
  space_id/tray_icons_space_id cross-space claim
  refused); JARVIS tray-icons-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/upgrade-version-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC upgrade.version
  under the global_legacy envelope (payload
  space_id/upgrade_version_space_id cross-space claim
  refused); JARVIS upgrade-version-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/html-text-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC html.text
  under the global_legacy envelope (payload
  space_id/html_text_space_id cross-space claim
  refused); JARVIS html-text-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/link-header-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC link.header
  under the global_legacy envelope (payload
  space_id/link_header_space_id cross-space claim
  refused); JARVIS link-header-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/web-extract-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC web.extract
  under the global_legacy envelope (payload
  space_id/web_extract_space_id cross-space claim
  refused); JARVIS web-extract-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
- sidecar/src/center-status-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC center.status
  under the real Space envelope when space_id is given, else the
  global_legacy envelope (payload
  space_id/center_status_space_id cross-space claim
  refused); JARVIS center-status-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/iso-time-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC iso.time
  under the global_legacy envelope (legacy API carries no
  Space claim; payload
  space_id/iso_time_space_id cross-space claim
  refused); JARVIS iso-time-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/artifacts-cli-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC artifacts.cli
  under the global_legacy envelope (legacy API carries no
  Space claim; payload
  space_id/artifacts_cli_space_id cross-space claim
  refused); JARVIS artifacts-cli-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/search-tokens-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC search.tokens
  under the global_legacy envelope (legacy API carries no
  Space claim; payload
  space_id/search_tokens_space_id cross-space claim
  refused); JARVIS search-tokens-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/correction-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC intel.correction
  under the caller real Space envelope (invalid Space claim
  under global_legacy; payload
  space_id/correction_space_id cross-space claim
  refused); JARVIS correction-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/build-info-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC build.info
  under the global_legacy envelope
  (payload space_id/build_info_space_id cross-space claim
  refused); JARVIS build-info-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/dependency-probe-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC dependency.probe
  under the global_legacy envelope
  (payload space_id/dependency_probe_space_id cross-space claim
  refused); JARVIS dependency-probe-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/sqlite-no-mmap-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC sqlite.no_mmap
  under the global_legacy envelope
  (payload space_id/sqlite_no_mmap_space_id cross-space claim
  refused); JARVIS sqlite-no-mmap-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/pid-probe-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC process.pid_probe
  under the global_legacy envelope
  (payload space_id/pid_probe_space_id cross-space claim
  refused); JARVIS pid-probe-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/system-metrics-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC system.metrics
  under the global_legacy envelope
  (payload space_id/system_metrics_space_id cross-space claim
  refused); JARVIS system-metrics-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/dead-letter-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC hooks.dead_letter
  under the global_legacy envelope
  (payload space_id/dead_letter_space_id cross-space claim
  refused); JARVIS dead-letter-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/percentile-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC stats.percentile
  under the global_legacy envelope
  (payload space_id/percentile_space_id cross-space claim
  refused); JARVIS percentile-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/chunking-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC batch.chunked
  under the global_legacy envelope
  (payload space_id/chunking_space_id cross-space claim
  refused); JARVIS chunking-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/windowing-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC window.sliding
  under the global_legacy envelope
  (payload space_id/windowing_space_id cross-space claim
  refused); JARVIS windowing-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/dated-archive-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC archive.dated
  under the global_legacy envelope
  (payload space_id/dated_archive_space_id cross-space claim
  refused); JARVIS dated-archive-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/text-decode-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC text.decode
  under the global_legacy envelope
  (payload space_id/text_decode_space_id cross-space claim
  refused); JARVIS text-decode-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/life-care-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC life.care
  under the caller real Space envelope, invalid Space claim under
  global_legacy
  (payload space_id/life_care_space_id cross-space claim
  refused); JARVIS life-care-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/voice-turns-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC voice.turns
  under the global_legacy envelope, no Space claimed
  (payload space_id/voice_turns_space_id cross-space claim
  refused); JARVIS voice-turns-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/business-card-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC office.business_card
  under the global_legacy envelope, no Space claimed
  (payload space_id/business_card_space_id cross-space claim
  refused); JARVIS business-card-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/survey-analysis-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC survey.analysis
  under the stripped caller Space envelope, blank Space via
  global_legacy
  (payload space_id/survey_analysis_space_id cross-space claim
  refused); JARVIS survey-analysis-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).

- sidecar/src/feature-flags-judgement.ts: validator judgement form after
  packages/shared/src/validators/*
  @ 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77 (MIT; packages/shared
  package.json license=MIT, root LICENSE MIT, no enterprise/ee
  paths, no upstream root NOTICE; upstream source not checked out
  or copied). IPC feature.flags
  under the caller true Space envelope on evaluate, blank/non-text
  Space and define via global_legacy
  (payload space_id/feature_flags_space_id cross-space claim
  refused); JARVIS feature-flags-judgement
  criteria preserved verbatim (80000-case differential parity vs
  deleted Python, 0 mismatches).
````

#### `src/integrations/paperclip/SBOM-paperclip.json` (md5 `12a035768ae3c862e31702f9d9339c89`, 610360 bytes, verbatim)

````json
{
  "modules": [
    {
      "dependencies_introduced": [],
      "feature_flag": "JARVIS_PAPERCLIP_BUDGET_ENABLED (default on; explicit 0/false/off/no disables approval creation only)",
      "jarvis_path": "src/integrations/paperclip/budget_policy.py",
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Behaviour re-implemented in Python (no verbatim copy, no upstream code executed); scopes company/agent/project adapted to Jarvis space/agent/department keyed by immutable IDs, every policy/evaluation/incident carries space_id (upstream companyId); core-fusion B single soft-budget evaluator: advanced_config.budget_status adapter + config_consumption true soft alert and approval todo, hard_stop_enabled always False in Jarvis wiring (Hughes: no hard budget cap, soft reminder only, never blocks/pauses); unpriced usage surfaced as soft warning; BudgetMetric.TOKENS Jarvis adaptation; former a2a read-only view deleted; no DB schema, routes, UI, adapters, or Cloud paths taken. Core-fusion batch2 B: single budget evaluator for all surfaces (employee/cost/a2a-cap adapters, duplicate判定 deleted); billed_micro_usd metric and evaluate_usd_budget/evaluation_view Jarvis adaptations; soft surface blocks_work=False, user-set limits caller-owned hard execution. Dual-engine fifth batch (2026-12-19): budget judgement true-ported to TypeScript sole authority sidecar/src/budget-policy.ts (IPC budget.policy, Space envelope guard, fail-closed no fallback); Python budget_policy.py judgement deleted, shapes/adapter only over src/dual_engine/budget.py. Core-fusion batch4 A (semantic merge into integration): voice cloud-TTS daily/monthly caps converged as adapter over the TS sole engine (local spent+estimate>cap comparison deleted, per-Space ledger split with account-total observed, gateway Space membership server-verified, Bot tool server-contextvar only; user-set cap hard execution preserved, unpriced soft warning, blocks_work=False).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/budget-policy.ts) + Python shape adapter; no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/types/budget.ts",
        "packages/shared/src/validators/budget.ts",
        "packages/shared/src/constants.ts",
        "server/src/services/budgets.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/workbench/advanced_config.py",
        "src/gateway/config_consumption.py",
        "src/ai/budget.py",
        "src/ai/team_service.py",
        "src/cost/cost_manager.py",
        "src/cost/cost_tracker.py",
        "src/gateway/a2a.py",
        "src/voice/providers.py"
      ],
      "wiring_status": "wired default on: single budget evaluation engine for soft/employee/cost/cap/voice-TTS surfaces"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "JARVIS_PAPERCLIP_ACCOUNT_HANDLE_ENABLED (default on; explicit 0/false/off/no rolls back)",
      "jarvis_path": "src/integrations/paperclip/account_handle.py",
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "TypeScript-to-Python code-level rewrite (not verbatim, no upstream code executed); default on, wired into Model Hub account handling (advisory handle + insert guard, fail-open); legacy unsafe ids yield handle None and are never renamed/rejected; secret-validator module not ported, only its semantic constraint carried.",
      "notice_file": null,
      "port_type": "rewrite (TypeScript->Python code-level; no TS text copied verbatim)",
      "upstream_paths": [
        "packages/shared/src/account-handle.ts"
      ],
      "upstream_tests": [
        "packages/shared/src/account-handle.test.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/model_hub/service.py"
      ],
      "wiring_status": "wired default on: Model Hub account handling, advisory handle + insert guard (fail-open)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed 503)",
      "jarvis_path": "src/dual_engine/workflow_definition.py",
      "jarvis_paths": [
        "src/dual_engine/workflow_definition.py",
        "sidecar/src/workflow-definition.ts",
        "src/workflow/definition.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine eleventh batch (2026-12-19): workflow definition normalisation/graph validation judgement true-ported to TypeScript sole authority sidecar/src/workflow-definition.ts (IPC workflow.definition, Space envelope guard, fail-closed 503 no fallback); Python src/workflow/definition.py judgement deleted, adapter only over src/dual_engine/workflow_definition.py. Validator form after packages/shared/src/validators/*; JARVIS node types/limits/error codes preserved. Runtime condition evaluation over live variables stays Python (context never crosses IPC).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/workflow-definition.ts) + Python adapter; validator form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators/"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/workflow/definition.py"
      ],
      "wiring_status": "wired default on: workflow definition create/update/duplicate/import judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, nothing restarted)",
      "jarvis_path": "src/dual_engine/bot_patrol.py",
      "jarvis_paths": [
        "src/dual_engine/bot_patrol.py",
        "sidecar/src/bot-patrol.ts",
        "src/ai/bot_patrol.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine fourteenth batch (2026-12-19): Bot stall judgement (protected/terminal/ok/stalled, progress-snapshot fingerprint) and restart-guardrail judgement (window cap, probation stricter cap, escalation window, exponential backoff) true-ported to TypeScript sole authority sidecar/src/bot-patrol.ts (IPC bot.patrol, Space envelope guard, fail-closed no fallback, nothing restarted when the core is down); Python src/ai/bot_patrol.py judgement deleted, adapter only over src/dual_engine/bot_patrol.py (persisted patrol state, pumps, audit, notifications stay Python). Heartbeat watchdog decision form after packages/db/src/schema/heartbeat_run_watchdog_decisions.ts and doc/TASK-WATCHDOG.md; JARVIS criteria preserved verbatim (341-case differential parity vs deleted Python, 0 mismatches); snapshot fingerprint keeps the exact Python json+sha256 byte form for persisted-state compatibility.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/bot-patrol.ts) + Python adapter; heartbeat watchdog decision form, no verbatim copy",
      "upstream_paths": [
        "packages/db/src/schema/heartbeat_run_watchdog_decisions.ts",
        "doc/TASK-WATCHDOG.md"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/bot_patrol.py"
      ],
      "wiring_status": "wired default on: bot patrol stall assessment and restart guardrail judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, nightly job raises and retries)",
      "jarvis_path": "src/dual_engine/audit_reconcile.py",
      "jarvis_paths": [
        "src/dual_engine/audit_reconcile.py",
        "sidecar/src/audit-reconcile.ts",
        "src/workflow/audit_reconciliation.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine fifteenth batch (2026-12-19): approval/audit reconciliation gap classification (missing/duplicate/mismatched/orphan decided events, missing expired/requested/card_created events, chain integrity/coverage holes, severities, messages, totals, counts) true-ported to TypeScript sole authority sidecar/src/audit-reconcile.ts (IPC audit.reconcile, Space envelope guard with global_legacy bucket for the global nightly run, fail-closed no fallback, no zero-gap report fabricated when the core is down); Python src/workflow/audit_reconciliation.py judgement deleted, adapter only over src/dual_engine/audit_reconcile.py (store queries, event matching, chain verification execution, report file stay Python). Approval decision/validator form after packages/shared/src/validators/approval.ts and packages/db/src/schema/approvals.ts; JARVIS criteria preserved verbatim (300-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/audit-reconcile.ts) + Python adapter; approval decision/validator form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators/approval.ts",
        "packages/db/src/schema/approvals.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/workflow/audit_reconciliation.py"
      ],
      "wiring_status": "wired default on: nightly approval/audit reconciliation gap classification"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, search raises)",
      "jarvis_path": "src/dual_engine/knowledge_abstention.py",
      "jarvis_paths": [
        "src/dual_engine/knowledge_abstention.py",
        "sidecar/src/knowledge-abstention.ts",
        "src/knowledge/abstention.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine seventeenth batch A (2026-12-19): knowledge relevance-abstention judgement (calibrated profiles, declaration completeness, env threshold parsing, floor/cross-document gap/strong match/lexical rescue/degenerate decision, reasons, calibration metadata) true-ported to TypeScript sole authority sidecar/src/knowledge-abstention.ts (IPC knowledge.abstention, Space envelope guard with bound Space or global_legacy bucket, fail-closed no fallback, no verdict fabricated when the core is down); Python src/knowledge/abstention.py judgement deleted, adapter only over src/dual_engine/knowledge_abstention.py (env shape extraction, embedding, search, hit assembly stay Python; chunk content never crosses IPC). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (488-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/knowledge-abstention.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/knowledge/abstention.py"
      ],
      "wiring_status": "wired default on: knowledge search relevance abstention"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, scan raises)",
      "jarvis_path": "src/dual_engine/license_assessment.py",
      "jarvis_paths": [
        "src/dual_engine/license_assessment.py",
        "sidecar/src/license-assessment.ts",
        "src/intel/licenses.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine eighteenth batch A (2026-12-19): licence judgement (restrictive-first LICENSE detection, evidence phrase, raw SHA-256, runtime blacklist, non-OSI refusal, copyleft note obligation, unknown refusal, exact reason texts) true-ported to TypeScript sole authority sidecar/src/license-assessment.ts (IPC license.assessment, Space envelope guard with global_legacy bucket, fail-closed no fallback, no allowed verdict fabricated when the core is down); Python src/intel/licenses.py judgement deleted, adapter only over src/dual_engine/license_assessment.py (GitHub fetching, candidate/proposal assembly, persistence stay Python; public LICENSE text crosses IPC, never user content). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (717-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/license-assessment.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/intel/licenses.py"
      ],
      "wiring_status": "wired default on: intel licence assessment and adoptability decision"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, scan raises)",
      "jarvis_path": "src/dual_engine/version_change.py",
      "jarvis_paths": [
        "src/dual_engine/version_change.py",
        "sidecar/src/version-change.ts",
        "src/intel/changes.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine nineteenth batch A (2026-12-19): version-change judgement (first capture is not a change, failed fetch never creates or poisons a change, release failure compares commits only, legacy snapshot tag compat, exact reason texts) true-ported to TypeScript sole authority sidecar/src/version-change.ts (IPC version.change, Space envelope guard with global_legacy bucket, fail-closed no fallback, no change verdict fabricated when the core is down); Python src/intel/changes.py judgement deleted, adapter only over src/dual_engine/version_change.py (GitHub fetching, snapshot/change persistence, report assembly stay Python; version/tag/commit public metadata crosses IPC, never user content). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (7488-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/version-change.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/intel/changes.py"
      ],
      "wiring_status": "wired default on: intel version change detection"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, scan raises)",
      "jarvis_path": "src/dual_engine/intel_proposal.py",
      "jarvis_paths": [
        "src/dual_engine/intel_proposal.py",
        "sidecar/src/intel-proposal.ts",
        "src/intel/proposals.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine twentieth batch A (2026-12-19): intel-proposal judgement (licence not adoptable never adoptable/borrow only, missing/fake adopt, partial adapt, no gap borrow, effort/risk/summary texts) true-ported to TypeScript sole authority sidecar/src/intel-proposal.ts (IPC intel.proposal, Space envelope guard with global_legacy bucket, fail-closed no fallback, no proposal fabricated when the core is down); Python src/intel/proposals.py judgement deleted, adapter only over src/dual_engine/intel_proposal.py (GitHub fetching, gap analysis, proposal persistence, report assembly stay Python; candidate name/repo, licence conclusion and gap statuses public metadata crosses IPC, never user content). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (2867-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/intel-proposal.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/intel/proposals.py"
      ],
      "wiring_status": "wired default on: intel integration proposal judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, nothing allowed/submitted/counted)",
      "jarvis_path": "src/dual_engine/probation_gate.py",
      "jarvis_paths": [
        "src/dual_engine/probation_gate.py",
        "sidecar/src/probation-gate.ts",
        "src/ai/probation.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine twenty-first batch A (2026-12-19): Bot probation/graduated-authority judgement (three states/levels, required approval streak, high-risk kinds, allow/needs-approval/deny decisions and reasons, counter/promotion transitions, manual demotion streak reset, legacy record reads promoted, history trim) true-ported to TypeScript sole authority sidecar/src/probation-gate.ts (IPC probation.gate, Space envelope guard with global_legacy bucket, fail-closed no fallback, nothing allowed/submitted/counted when the core is down); Python src/ai/probation.py judgement deleted, adapter only over src/dual_engine/probation_gate.py (Bot record, approval workflow submit/decide, pending bookkeeping, history events, audit, persistence stay Python; state/counters/action kind-risk enums/pending statuses cross IPC, never bot key/summary/approver/reason). Approval decision/validator form after packages/shared/src/validators/approval.ts and packages/db/src/schema/approvals.ts; JARVIS criteria preserved verbatim (2469-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/probation-gate.ts) + Python adapter; approval decision/validator form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators/approval.ts",
        "packages/db/src/schema/approvals.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/probation.py"
      ],
      "wiring_status": "wired default on: Bot probation/graduated-authority judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, scan raises, no gap record fabricated)",
      "jarvis_path": "src/dual_engine/intel_capability.py",
      "jarvis_paths": [
        "src/dual_engine/intel_capability.py",
        "sidecar/src/intel-capability.ts",
        "src/intel/capabilities.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine twenty-second batch A (2026-12-19): capability-gap judgement (capability-map four-state parsing, candidate topic relevance matching with stopword fence, full gap records with exact note texts) true-ported to TypeScript sole authority sidecar/src/intel-capability.ts (IPC intel.capability, Space envelope guard with global_legacy bucket, fail-closed no fallback, no gap record fabricated when the core is down); Python src/intel/capabilities.py judgement deleted, adapter only over src/dual_engine/intel_capability.py (capability-map file reading, GitHub fetching, gap persistence, report assembly stay Python; candidate name/description/topics/repo and in-repo capability map text cross IPC, never user content or credentials). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (4822-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/intel-capability.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/intel/capabilities.py"
      ],
      "wiring_status": "wired default on: intel capability-gap judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, validation raises, registration refused before any overlay write)",
      "jarvis_path": "src/dual_engine/vendor_preset.py",
      "jarvis_paths": [
        "src/dual_engine/vendor_preset.py",
        "sidecar/src/vendor-preset.ts",
        "src/ai/vendor_presets.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine twenty-third batch A (2026-12-19): vendor preset judgement (no preset ever carries an api_key judged on key-name presence only, https base_url with built-in local-Ollama exception, supported provider names, cross-table id uniqueness, compat label/base_url/model keys, model names with volcengine_ark exception, custom-preset registration planning with exact refusal texts) true-ported to TypeScript sole authority sidecar/src/vendor-preset.ts (IPC vendor.preset, Space envelope guard with global_legacy bucket, fail-closed no fallback, no problem list fabricated and no overlay write when the core is down); Python src/ai/vendor_presets.py judgement deleted, adapter only over src/dual_engine/vendor_preset.py (preset tables, custom overlay file reading/writing and gateway endpoint stay Python; preset ids/labels/base_urls/model names cross IPC, an api_key value never does). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (5300-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/vendor-preset.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/vendor_presets.py"
      ],
      "wiring_status": "wired default on: vendor preset validation/registration judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, forecast raises, no projection fabricated)",
      "jarvis_path": "src/dual_engine/series_forecast.py",
      "jarvis_paths": [
        "src/dual_engine/series_forecast.py",
        "sidecar/src/series-forecast.ts",
        "src/common/forecast.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine twenty-fourth batch A (2026-12-19): series forecast judgement (sample/step validation with exact refusal texts, least-squares fit over x=0..n-1, non-negative projection, trend classification from slope relative to mean beyond 1%, confidence from R-squared scaled by sample size, empty/single-sample zero-confidence contract) true-ported to TypeScript sole authority sidecar/src/series-forecast.ts (IPC forecast.series, Space envelope guard with global_legacy bucket, fail-closed no fallback, no projection fabricated when the core is down); Python src/common/forecast.py judgement deleted including numpy least squares, adapter only over src/dual_engine/series_forecast.py (series sources stay Python; only numeric samples and step count cross IPC, string sample content never does). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (4299-case differential parity vs deleted Python, 0 mismatches; exact 1% trend boundary follows the stated rule where the deleted numpy SVD fit rounded either way).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/series-forecast.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/forecast.py"
      ],
      "wiring_status": "wired default on: series forecast judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, statistics call raises, no summary fabricated)",
      "jarvis_path": "src/dual_engine/descriptive_stats.py",
      "jarvis_paths": [
        "src/dual_engine/descriptive_stats.py",
        "sidecar/src/descriptive-stats.ts",
        "src/common/descriptive_stats.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine twenty-fifth batch A (2026-12-19): descriptive statistics judgement (sample/threshold validation with exact refusal texts, summary count/mean/median/sample-std/min/max/sum, (mean, sample-std) pair, z-score outlier indices, empty/single-sample zero contract, max-abs scaling with result-overflow refusal) true-ported to TypeScript sole authority sidecar/src/descriptive-stats.ts (IPC stats.descriptive, Space envelope guard with global_legacy bucket, fail-closed no fallback, no summary fabricated when the core is down); Python src/common/descriptive_stats.py judgement deleted including numpy mean/median/std, adapter only over src/dual_engine/descriptive_stats.py (sample sources stay Python; only numeric samples and threshold cross IPC, string sample content never does). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (3132-case differential parity vs deleted Python, 0 mismatches, floats bitwise identical).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/descriptive-stats.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/descriptive_stats.py"
      ],
      "wiring_status": "wired default on: descriptive statistics judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, report call raises, no usage summary or suggestion list fabricated)",
      "jarvis_path": "src/dual_engine/artifact_report.py",
      "jarvis_paths": [
        "src/dual_engine/artifact_report.py",
        "sidecar/src/artifact-report.ts",
        "src/artifacts/report.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine twenty-sixth batch A (2026-12-19): artifact report judgement (latest write observation per workspace+path, workspace usage aggregation, cleanup suggestion classification -- failed/cancelled execution leftovers, version pileup, duplicate content, stale records -- execution outcome classification and final reclaimable-first sort) true-ported to TypeScript sole authority sidecar/src/artifact-report.ts (IPC artifacts.report, Space envelope guard with global_legacy bucket, fail-closed no fallback, no usage summary or suggestion list fabricated when the core is down; suggestions never delete anything); Python src/artifacts/report.py judgement deleted, adapter only over src/dual_engine/artifact_report.py (artifact index, filesystem verification, journal reading and text assembly stay Python; only encoded facts -- integer ids with string-sort ranks, versions, sizes, existence and status enums -- cross IPC, never a file path, hash value, execution id or file content). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (2700-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/artifact-report.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/artifacts/report.py"
      ],
      "wiring_status": "wired default on: artifact report judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, judgement call raises, no verdict fabricated)",
      "jarvis_path": "src/dual_engine/rate_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/rate_judgement.py",
        "sidecar/src/rate-judgement.ts",
        "src/common/rate_judgement.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine twenty-seventh batch A (2026-12-19): success-rate judgement (count/baseline validation with exact refusal texts, Beta-posterior mean, 95% credible interval, P(rate > baseline) on a deterministic grid, improved/regressed/inconclusive/insufficient verdict) true-ported to TypeScript sole authority sidecar/src/rate-judgement.ts (IPC rate.judgement, Space envelope guard with global_legacy bucket, fail-closed no fallback, no verdict fabricated when the core is down); Python src/common/rate_judgement.py judgement deleted, adapter only over src/dual_engine/rate_judgement.py (count sources stay Python; only the two counts and the baseline number cross IPC, never user content or a credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (3808-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/rate-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/rate_judgement.py"
      ],
      "wiring_status": "wired default on: success-rate judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, metrics call raises, no score fabricated)",
      "jarvis_path": "src/dual_engine/evaluation_metrics.py",
      "jarvis_paths": [
        "src/dual_engine/evaluation_metrics.py",
        "sidecar/src/evaluation-metrics.ts",
        "src/evaluation/metrics.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine twenty-eighth batch A (2026-12-19): numeric evaluation-metrics judgement (pass@k, accuracy, precision/recall/F1 binary/macro/micro/weighted, AUC-ROC, recall@k, precision@k, MRR, NDCG@k with zero contracts) true-ported to TypeScript sole authority sidecar/src/evaluation-metrics.ts (IPC evaluation.metrics, Space envelope guard with global_legacy bucket, fail-closed no fallback, no score fabricated when the core is down); Python src/evaluation/metrics.py judgement deleted, adapter only over src/dual_engine/evaluation_metrics.py (evaluation data stays Python; labels/items identity-encoded to integer codes, only codes/counts/scores/averaging enum cross IPC, never label text, user content or a credential; text metrics stay Python). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (6235-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/evaluation-metrics.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/evaluation/metrics.py"
      ],
      "wiring_status": "wired default on: numeric evaluation metrics"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, agreement call raises, no score fabricated)",
      "jarvis_path": "src/dual_engine/agreement_metrics.py",
      "jarvis_paths": [
        "src/dual_engine/agreement_metrics.py",
        "sidecar/src/agreement-metrics.ts",
        "src/evaluation/human_eval.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine twenty-ninth batch A (2026-12-19): inter-annotator agreement judgement (Cohen's kappa, Fleiss' kappa, Krippendorff's alpha interval form, majority-vote consensus with zero contracts) true-ported to TypeScript sole authority sidecar/src/agreement-metrics.ts (IPC evaluation.agreement, Space envelope guard with global_legacy bucket, fail-closed no fallback, no score fabricated when the core is down); Python src/evaluation/human_eval.py judgement deleted, adapter only over src/dual_engine/agreement_metrics.py (annotation data stays Python; labels identity-encoded to integer codes in first-appearance order, only codes and numeric ratings cross IPC, never label text, user content or a credential; mean aggregation stays in the descriptive-stats core). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (4700-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/agreement-metrics.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/evaluation/human_eval.py"
      ],
      "wiring_status": "wired default on: inter-annotator agreement metrics"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, report call raises, no report fabricated)",
      "jarvis_path": "src/dual_engine/ops_token_report.py",
      "jarvis_paths": [
        "src/dual_engine/ops_token_report.py",
        "sidecar/src/ops-token-report.ts",
        "src/ai/ops_console.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine thirtieth batch A (2026-12-19): ops token report judgement (per-Bot unit-cost buckets, weekly aggregation with waste points, fleet ranking / downgrade suggestion) true-ported to TypeScript sole authority sidecar/src/ops-token-report.ts (IPC ops.token_report, Space envelope guard with global_legacy bucket, fail-closed no fallback, no report fabricated when the core is down); Python src/ai/ops_console.py judgement deleted, adapter only over src/dual_engine/ops_token_report.py (usage rows stay Python; Bot/model names identity-encoded to integer codes and day strings to lexicographic ranks, only codes, ranks and numeric facts cross IPC, never a name, user content or a credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (1800-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/ops-token-report.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/ops_console.py"
      ],
      "wiring_status": "wired default on: inter-annotator ops token report"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, report call raises, no report fabricated)",
      "jarvis_path": "src/dual_engine/eval_report.py",
      "jarvis_paths": [
        "src/dual_engine/eval_report.py",
        "sidecar/src/evaluation-report.ts",
        "src/ai/eval_report.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine thirty-first batch A (2026-12-20): evaluation report judgement (window filter, outcome/feedback-type distributions, success/avg-score/replan/escalation/human-checkpoint rates, top failure feedback, per-goal rollup, healthy flag) true-ported to TypeScript sole authority sidecar/src/evaluation-report.ts (IPC evaluation.report, Space envelope guard with global_legacy bucket, fail-closed no fallback, no report fabricated when the core is down); Python src/ai/eval_report.py judgement deleted, adapter only over src/dual_engine/eval_report.py (evaluation history stays Python; feedback text and goal ids identity-encoded to integer codes and timestamps to epoch facts, only codes, epochs, scores and flags cross IPC, never feedback text, a goal id, user content or a credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (1500-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/evaluation-report.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/eval_report.py"
      ],
      "wiring_status": "wired default on: evaluation report"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, fleet call raises, no view fabricated)",
      "jarvis_path": "src/dual_engine/fleet_status.py",
      "jarvis_paths": [
        "src/dual_engine/fleet_status.py",
        "sidecar/src/fleet-status.ts",
        "src/ai/fleet_status.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine thirty-second batch A (2026-12-20): fleet status aggregation judgement (bots by probation state, routines by flag, circuits cooling down, headline running/active/queued/cooling) true-ported to TypeScript sole authority sidecar/src/fleet-status.ts (IPC fleet.status, Space envelope guard with global_legacy bucket, fail-closed no fallback, no view fabricated when the core is down); Python src/ai/fleet_status.py judgement deleted, adapter only over src/dual_engine/fleet_status.py (every source store stays Python; bot/routine/circuit identities never cross IPC, only probation-state and ledger-status integer codes, flags and typed counts, never a name, an id, user content or a credential; degraded section crosses as null and counts zero in headline). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (2000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/fleet-status.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/fleet_status.py"
      ],
      "wiring_status": "wired default on: fleet status"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, assessment raises, no verdict fabricated)",
      "jarvis_path": "src/dual_engine/radar_assessment.py",
      "jarvis_paths": [
        "src/dual_engine/radar_assessment.py",
        "sidecar/src/radar-assessment.ts",
        "src/ai/opportunity_radar.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine thirty-third batch A (2026-12-20): opportunity/risk radar verdict judgement (series favourable/adverse/watch, schedule overlap pairs, file disappeared/changed/event, goal overdue/stalled conversion) true-ported to TypeScript sole authority sidecar/src/radar-assessment.ts (IPC radar.assessment, Space envelope guard with signal Space / global_legacy bucket, fail-closed no fallback, no verdict fabricated when the core is down); Python src/ai/opportunity_radar.py judgement deleted, adapter only over src/dual_engine/radar_assessment.py (signal ledger, fingerprinting, forecast/z-score cores, finding construction and plan text stay Python; signal labels, Space ids, goal ids and file paths never cross IPC, only integer codes, interval indices with epoch facts, flags and the confidence number, never a name, an id, user content or a credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (3100-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/radar-assessment.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/opportunity_radar.py"
      ],
      "wiring_status": "wired default on: radar assessment"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, scan raises, no verdict fabricated)",
      "jarvis_path": "src/dual_engine/cost_anomaly.py",
      "jarvis_paths": [
        "src/dual_engine/cost_anomaly.py",
        "sidecar/src/cost-anomaly.ts",
        "src/ai/cost_anomaly.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine thirty-fourth batch A (2026-12-20): cost anomaly tier judgement (per-bot anomaly/normal/insufficient_data, overall not_configured/degraded/ready) true-ported to TypeScript sole authority sidecar/src/cost-anomaly.ts (IPC cost.anomaly, Space envelope guard with global_legacy bucket, fail-closed no fallback, no verdict fabricated when the core is down; statistics delegated inside TS to descriptive-stats core, no second formula); Python src/ai/cost_anomaly.py judgement deleted, adapter only over src/dual_engine/cost_anomaly.py (usage-row aggregation, report construction and ops single-ledger pause stay Python; bot identities and day strings never cross IPC, only integer bot indices, daily cost series and known/unknown row counts, never a name, an id, user content or a credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (2000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/cost-anomaly.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/cost_anomaly.py"
      ],
      "wiring_status": "wired default on: cost anomaly"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, estimate raises, no projection fabricated)",
      "jarvis_path": "src/dual_engine/sizing_estimate.py",
      "jarvis_paths": [
        "src/dual_engine/sizing_estimate.py",
        "sidecar/src/sizing-estimate.ts",
        "src/benchmarks/sizing.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine thirty-fifth batch A (2026-12-20): sizing estimate judgement (total events, storage bytes with 2x SQLite overhead, sustained eps, usable ceiling, single-writer bottleneck verdict) true-ported to TypeScript sole authority sidecar/src/sizing-estimate.ts (IPC sizing.estimate, Space envelope guard with global_legacy bucket, fail-closed no fallback, no projection fabricated when the core is down); Python src/benchmarks/sizing.py judgement deleted, adapter only over src/dual_engine/sizing_estimate.py (benchmark harness measurement and CLI surface stay Python; only numeric facts cross IPC, never a name, an id, user content or a credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (2001-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/sizing-estimate.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/benchmarks/sizing.py"
      ],
      "wiring_status": "wired default on: sizing estimate"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no verdict fabricated)",
      "jarvis_path": "src/dual_engine/l10k_benchmark.py",
      "jarvis_paths": [
        "src/dual_engine/l10k_benchmark.py",
        "sidecar/src/l10k-benchmark.ts",
        "src/ai/l10k.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine thirty-sixth batch A (2026-12-20): l10k benchmark judgement (register validation, record anti-cheat verdict order, VHL ratio, baseline aggregation with main/held-out isolation) true-ported to TypeScript sole authority sidecar/src/l10k-benchmark.ts (IPC l10k.benchmark, Space envelope guard with global_legacy bucket, fail-closed no fallback, no verdict fabricated when the core is down); Python src/ai/l10k.py judgement deleted, adapter only over src/dual_engine/l10k_benchmark.py (registry state, id allocation and audit trail stay Python; only level codes, flags and numeric facts cross IPC, never a task name, an id, user content or a credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (2000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/l10k-benchmark.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/l10k.py"
      ],
      "wiring_status": "wired default on: l10k benchmark"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, decompose raises, no passing verdict fabricated)",
      "jarvis_path": "src/dual_engine/planner_contract.py",
      "jarvis_paths": [
        "src/dual_engine/planner_contract.py",
        "sidecar/src/planner-contract.ts",
        "src/ai/planner_contract.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine thirty-seventh batch A (2026-12-20): planner contract judgement (capability-existence layer, required-input layer, default input-requirements table, fail-open introspection verdict) true-ported to TypeScript sole authority sidecar/src/planner-contract.ts (IPC planner.contract, Space envelope guard with global_legacy bucket, fail-closed no fallback, no passing verdict fabricated when the core is down); Python src/ai/planner_contract.py judgement deleted, adapter only over src/dual_engine/planner_contract.py (decomposition, registry introspection and error surface stay Python; only capability ids, required-input key names and input presence flags cross IPC, never a task name, a goal id, an input value, user content or a credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (2000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/planner-contract.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/planner_contract.py"
      ],
      "wiring_status": "wired default on: planner contract"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, a Key with a limit row is blocked KEY_LIMIT_EVALUATION_UNAVAILABLE, no allowed verdict fabricated)",
      "jarvis_path": "src/dual_engine/key_limit.py",
      "jarvis_paths": [
        "src/dual_engine/key_limit.py",
        "sidecar/src/key-limit.ts",
        "src/ai/key_limits.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine thirty-eighth batch A (2026-12-20): key limit judgement (revoked / model scope / period spend cap, two-phase spend read preserving revoked-before-ledger order) true-ported to TypeScript sole authority sidecar/src/key-limit.ts (IPC key.limit, Space envelope guard with global_legacy bucket, fail-closed no fallback, a Key with a limit row blocked KEY_LIMIT_EVALUATION_UNAVAILABLE when the core is down, no limit row never reaches the core); Python src/ai/key_limits.py judgement deleted, adapter only over src/dual_engine/key_limit.py (limit store, spend ledger read, limit_exceeded status write + audit and detail wording stay Python; only status enum, allowed model ids, requested model id, cap/cost numbers and period days cross IPC, never a config id, never Key material, never user content). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (2000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/key-limit.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/key_limits.py"
      ],
      "wiring_status": "wired default on: key limit"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, classify/tool-category raise 503 GovernanceError and the whitelist default denies, no fabricated verdict)",
      "jarvis_path": "src/dual_engine/governance_dispatch.py",
      "jarvis_paths": [
        "src/dual_engine/governance_dispatch.py",
        "sidecar/src/governance-dispatch.ts",
        "src/ai/governance_control.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine thirty-ninth batch A (2026-12-20): governance dispatch judgement (data-level channel/cloud fallback, tool risk category for the per-Bot whitelist default) true-ported to TypeScript sole authority sidecar/src/governance-dispatch.ts (IPC governance.dispatch, Space envelope guard with global_legacy bucket, fail-closed no fallback, classify/tool-category raise 503 GovernanceError when the core is down, whitelist default denies, explicit whitelist/emergency stop never reach the core, grant classifies before mutating); Python src/ai/governance_control.py judgement deleted, adapter only over src/dual_engine/governance_dispatch.py (persisted governance state, audit chain and credential scrubbing stay Python; only the level string and the tool name cross IPC, never user content, never credentials, never a Bot key). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (2000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/governance-dispatch.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/governance_control.py"
      ],
      "wiring_status": "wired default on: governance dispatch"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, allowed=false with reason=core_unavailable, no fabricated open gate)",
      "jarvis_path": "src/dual_engine/automation_gate.py",
      "jarvis_paths": [
        "src/dual_engine/automation_gate.py",
        "sidecar/src/automation-gate.ts",
        "src/automation/gate.py",
        "src/automation/observe.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine fortieth batch A (2026-12-20): automation gate judgement (assembly/backend/principal/Space four gates, observation enable + human principal) true-ported to TypeScript sole authority sidecar/src/automation-gate.ts (IPC automation.gate, Space envelope guard with global_legacy bucket, fail-closed no fallback, allowed=false reason=core_unavailable when the core is down); Python src/automation/gate.py + src/automation/observe.py judgement deleted, adapters only over src/dual_engine/automation_gate.py (config/env reading, identity resolution, Space membership and per-Space desktop switch stay Python, gathered in old short-circuit order; only env config values, backend names, principal presence+kind and Space presence+member/desktop booleans cross IPC, never a principal name, never a space_id). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (2000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/automation-gate.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/automation/gate.py",
        "src/automation/observe.py"
      ],
      "wiring_status": "wired default on: automation gate"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, level=strained and throttle=defer with reason=core_unavailable, no fabricated calm verdict)",
      "jarvis_path": "src/dual_engine/resource_steward.py",
      "jarvis_paths": [
        "src/dual_engine/resource_steward.py",
        "sidecar/src/resource-steward.ts",
        "src/ai/resource_steward.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine forty-first batch A (2026-12-20): resource steward judgement (pressure level thresholds, owner-activity window, hysteresis state machine, task-weight normalisation, run/slow/defer throttle mapping) true-ported to TypeScript sole authority sidecar/src/resource-steward.ts (IPC resource.steward, Space envelope guard with global_legacy bucket, fail-closed no fallback, level=strained/throttle=defer when the core is down); Python src/ai/resource_steward.py judgement deleted, adapter only over src/dual_engine/resource_steward.py (psutil sampling, activity timestamps, sample cache and hysteresis state storage stay Python; only cpu/mem percentages, owner-signal ages, hysteresis state and task-weight kind+value cross IPC, never a path, never a timestamp; sampling failure stays conservatively normal without fabricated numbers). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (2000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/resource-steward.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/resource_steward.py"
      ],
      "wiring_status": "wired default on: resource steward"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, keep with reason=core_unavailable, no fabricated archive or delete verdict)",
      "jarvis_path": "src/dual_engine/retention_policy.py",
      "jarvis_paths": [
        "src/dual_engine/retention_policy.py",
        "sidecar/src/retention-policy.ts",
        "src/kernels/retention/policy.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine forty-second batch A (2026-12-20): retention policy judgement (no-delete/archive-only/configurable dispatch, legal hold first, immutable originals never deleted, derivative horizon purge) true-ported to TypeScript sole authority sidecar/src/retention-policy.ts (IPC retention.policy, Space envelope guard with global_legacy bucket, fail-closed no fallback, keep when the core is down); Python src/kernels/retention/policy.py judgement deleted, adapter only over src/dual_engine/retention_policy.py (record/hold registries, archival target, metrics and manager hard guard stay Python; only policy kind, under-hold boolean, lifecycle state, configured mode, record class, age in days and delete horizon cross IPC, never a record id, hold id, timestamp or path). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (2000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/retention-policy.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/kernels/retention/policy.py"
      ],
      "wiring_status": "wired default on: retention policy"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, parse NO_DELETE safe default / estimate raises / check_thresholds warns core_unavailable, no fabricated delete horizon or capacity number)",
      "jarvis_path": "src/dual_engine/retention_planning.py",
      "jarvis_paths": [
        "src/dual_engine/retention_planning.py",
        "sidecar/src/retention-planning.ts",
        "src/kernels/retention/config.py",
        "src/kernels/retention/capacity.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine forty-third batch A (2026-12-20): retention planning judgement (JARVIS_RETENTION_POLICY spec parse, capacity estimate/headroom, threshold warnings) true-ported to TypeScript sole authority sidecar/src/retention-planning.ts (IPC retention.planning, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/kernels/retention/config.py + capacity.py judgement deleted, adapters only over src/dual_engine/retention_planning.py (environment read, record registry, CapacityReport state and warning accumulation stay Python; only operator config spec string, record count, average record bytes, storage limit, headroom ratio and warn ratio cross IPC, never a record id, hold id, timestamp, path or record content). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (1272-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/retention-planning.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/kernels/retention/config.py",
        "src/kernels/retention/capacity.py"
      ],
      "wiring_status": "wired default on: retention planning"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated presentation)",
      "jarvis_path": "src/dual_engine/avatar_presentation.py",
      "jarvis_paths": [
        "src/dual_engine/avatar_presentation.py",
        "sidecar/src/avatar-presentation.ts",
        "src/avatar_state/presentation.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine forty-fourth batch A (2026-12-20): avatar presentation judgement (14-mascot x 13-state badge/animation/reduced-motion mapping, collaborating activity badge, per-state detail keys) true-ported to TypeScript sole authority sidecar/src/avatar-presentation.ts (IPC avatar.presentation, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/avatar_state/presentation.py judgement deleted, adapter only over src/dual_engine/avatar_presentation.py (avatar identity, state engine, STATE_LABELS_ZH label authority and detail values stay Python; only mascot index, state enum and collaborating boolean cross IPC batched, never an avatar_id, bot id, waiting prompt, blocked reason or waiting-on name). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (4680-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/avatar-presentation.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/avatar_state/presentation.py"
      ],
      "wiring_status": "wired default on: avatar presentation"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated channel verdict)",
      "jarvis_path": "src/dual_engine/update_channel.py",
      "jarvis_paths": [
        "src/dual_engine/update_channel.py",
        "sidecar/src/update-channel.ts",
        "src/upgrade/channels.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine forty-fifth batch A (2026-12-20): update channel judgement (stable/testing normalisation, legacy manifest channel inference, PEP 440 prerelease detection, per-channel release eligibility) true-ported to TypeScript sole authority sidecar/src/update-channel.ts (IPC update.channel, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/upgrade/channels.py judgement deleted, adapter only over src/dual_engine/update_channel.py (release manifest, signature verification, download and install stay Python; only channel value, version string and explicit manifest channel value cross IPC batched, never a manifest URL, signature, file path or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (4679-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/update-channel.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/upgrade/channels.py"
      ],
      "wiring_status": "wired default on: update channel"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated policy verdict)",
      "jarvis_path": "src/dual_engine/update_policy.py",
      "jarvis_paths": [
        "src/dual_engine/update_policy.py",
        "sidecar/src/update-policy.ts",
        "src/upgrade/autoupdate.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine forty-sixth batch A (2026-12-20): update policy judgement (off/notify/auto normalisation, allow-unsigned truthy table, three-phase auto-update decision) true-ported to TypeScript sole authority sidecar/src/update-policy.ts (IPC update.policy, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/upgrade/autoupdate.py judgement deleted, adapter only over src/dual_engine/update_policy.py (release manifest, signature verification, download and install stay Python; only operator policy value, allow-unsigned value, check status enum, has-release and signature-verified booleans cross IPC, never a version string, manifest URL, signature, file path or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (1066-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/update-policy.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/upgrade/autoupdate.py"
      ],
      "wiring_status": "wired default on: update policy"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated valid record)",
      "jarvis_path": "src/dual_engine/release_record.py",
      "jarvis_paths": [
        "src/dual_engine/release_record.py",
        "sidecar/src/release-record.ts",
        "src/upgrade/release_record.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine forty-seventh batch A (2026-12-20): release record judgement (version-step classification, commit/sha256 shape, required fields, change entries, acceptance-12/eight-piece completeness) true-ported to TypeScript sole authority sidecar/src/release-record.ts (IPC release.record, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/upgrade/release_record.py judgement deleted, adapter only over src/dual_engine/release_record.py (record, acceptance/eight-piece texts, strict semver parsing via packaging and CLI stay Python; only version strings with parsed triples, commit and sha256 strings, per-field empty booleans, change-entry count and acceptance boolean arrays cross IPC, never a record field value, change text, file path or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (16903-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/release-record.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/upgrade/cli.py"
      ],
      "wiring_status": "wired default on: release record"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated valid matrix)",
      "jarvis_path": "src/dual_engine/compat_matrix.py",
      "jarvis_paths": [
        "src/dual_engine/compat_matrix.py",
        "sidecar/src/compat-matrix.ts",
        "src/upgrade/compat_matrix.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine forty-eighth batch A (2026-12-20): compat matrix judgement (eight surfaces present, note/evidence non-empty, missing sorted, first lacking row) true-ported to TypeScript sole authority sidecar/src/compat-matrix.ts (IPC compat.matrix, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/upgrade/compat_matrix.py judgement deleted, adapter only over src/dual_engine/compat_matrix.py (MATRIX table and markdown rendering stay Python; only surface enum values and note/evidence empty booleans cross IPC, never a component/note/evidence text, file path or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (6147-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/compat-matrix.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/upgrade/cli.py"
      ],
      "wiring_status": "wired default on: compat matrix"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated ticket verdict)",
      "jarvis_path": "src/dual_engine/support_ticket.py",
      "jarvis_paths": [
        "src/dual_engine/support_ticket.py",
        "sidecar/src/support-ticket.ts",
        "src/support/tickets.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine forty-ninth batch A (2026-12-20): support ticket judgement (create validation/caps/default category/initial status, list status validation/filter/created_at descending order, open/in_progress/closed transition table with unknown status refused before lookup) true-ported to TypeScript sole authority sidecar/src/support-ticket.ts (IPC support.ticket, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/support/tickets.py judgement deleted, adapter only over src/dual_engine/support_ticket.py (JSON store, ticket ids, timestamps and history assembly stay Python; only subject/category empty booleans, status enum values and created_at string-sort ranks cross IPC, never a subject/body/category/reporter text, ticket id, file path or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (3121-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/support-ticket.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/support/tickets.py"
      ],
      "wiring_status": "wired default on: support ticket"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated migratability verdict)",
      "jarvis_path": "src/dual_engine/plugin_migration.py",
      "jarvis_paths": [
        "src/dual_engine/plugin_migration.py",
        "sidecar/src/plugin-migration.ts",
        "src/gateway/plugin_migration.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine fiftieth batch A (2026-12-20): legacy-plugin migratability judgement (blocker order: declared-network credential gate, module-level third-party hard dependency, subprocess, fixed-path write, cross-call stateful data; migratable notes selection in network/optional/param-write/soft-state order, needs_network on every verdict) true-ported to TypeScript sole authority sidecar/src/plugin-migration.ts (IPC plugin.migration, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/gateway/plugin_migration.py judgement deleted, adapter only over src/dual_engine/plugin_migration.py (AST analysis, inventory and conversion stay Python; only presence booleans cross IPC, never a plugin name, import/call/attribute name, source text, file path or credential; reason texts refilled locally). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (4896-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/plugin-migration.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/plugin_migration.py"
      ],
      "wiring_status": "wired default on: plugin migration"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated readiness verdict)",
      "jarvis_path": "src/dual_engine/twa_status.py",
      "jarvis_paths": [
        "src/dual_engine/twa_status.py",
        "sidecar/src/twa-status.ts",
        "src/twa/status.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine fifty-first batch A (2026-12-20): Android TWA / PWA readiness judgement (manifest display and required-icon matching with purpose substring and any-default quirks, host/assetlinks placeholder verdicts, next-step selection order, ready_to_build ignoring keystore warning and unfilled assetlinks) true-ported to TypeScript sole authority sidecar/src/twa-status.ts (IPC twa.status, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/twa/status.py judgement deleted, adapter only over src/dual_engine/twa_status.py (file reads, JSON parsing and user-facing texts stay Python; only presence/marker booleans and icon sizes/purpose cross IPC, never a host value, fingerprint value, package id, file path or keystore material; missing/step texts refilled locally). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (1527-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/twa-status.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/twa/status.py"
      ],
      "wiring_status": "wired default on: twa status"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated tuning verdict)",
      "jarvis_path": "src/dual_engine/voice_settings.py",
      "jarvis_paths": [
        "src/dual_engine/voice_settings.py",
        "sidecar/src/voice-settings.ts",
        "src/voice/settings.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine fifty-second batch A (2026-12-20): voice tuning judgement (silence-threshold option membership 400/600/800/1200, interrupt duration/cooldown ranges, stored-value sanitisation on load with float-silence and bool-cooldown quirks, JARVIS_VAD_MIN_SILENCE_MS environment override with Python int() parsing quirks) true-ported to TypeScript sole authority sidecar/src/voice-settings.ts (IPC voice.settings, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/voice/settings.py judgement deleted, adapter only over src/dual_engine/voice_settings.py (file reads/writes, JSON parsing and user-facing error texts stay Python; only typed facts -- value kind plus numeric value -- and the raw environment string cross IPC, never a file path, audio, transcript or credential; error texts refilled locally). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (24161-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/voice-settings.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/voice/settings.py",
        "src/gateway/voice.py"
      ],
      "wiring_status": "wired default on: voice settings"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated notification verdict)",
      "jarvis_path": "src/dual_engine/goal_notify.py",
      "jarvis_paths": [
        "src/dual_engine/goal_notify.py",
        "sidecar/src/goal-notify.ts",
        "src/tasks/goal_notify.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine fifty-third batch A (2026-12-20): goal outcome notification judgement (failed-subtask counting with Python int() summary parse and task-row fallback, real-artifact counting, state normalisation, five-outcome branch selection, int(float infinity) OverflowError quirk) true-ported to TypeScript sole authority sidecar/src/goal-notify.ts (IPC goal.notify, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/tasks/goal_notify.py judgement deleted, adapter only over src/dual_engine/goal_notify.py (goal text, artifact paths, needs-artifact text scan, notification wording and delivery stay Python; only typed facts -- value kinds, numeric values, system state/status enum strings and presence booleans -- cross IPC, never a goal id, goal text, artifact path or credential; wording refilled locally). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (303072-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/goal-notify.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/goal_notify.py",
        "src/gateway/ai_management.py"
      ],
      "wiring_status": "wired default on: goal notify"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, nothing sent and dedup slot not burned, no fabricated push verdict)",
      "jarvis_path": "src/dual_engine/push_ledger.py",
      "jarvis_paths": [
        "src/dual_engine/push_ledger.py",
        "sidecar/src/push-ledger.ts",
        "src/tasks/push_ledger.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine fifty-fourth batch A (2026-12-20): push notification dedup and result classification judgement (once-only gate with in-process plus ledger dedup marking, blank-account no-broadcast, sender-result status classification with reason precedence and Python int() conversion quirks including int(bytes) ASCII-only parse, ledger shape normalisation) true-ported to TypeScript sole authority sidecar/src/push-ledger.ts (IPC push.ledger, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/tasks/push_ledger.py judgement deleted, adapter only over src/dual_engine/push_ledger.py (kind, item id, notification text, url, tag, account, sending, ledger file IO and entry assembly stay Python; only typed facts -- presence booleans, value kinds, numeric values and the sender system reason string -- cross IPC, never an item id, title, body, url, tag, account or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (20863-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/push-ledger.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/push_ledger.py",
        "src/tasks/alert_push.py",
        "src/tasks/approval_push.py"
      ],
      "wiring_status": "wired default on: push ledger"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated status verdict)",
      "jarvis_path": "src/dual_engine/backend_d_status.py",
      "jarvis_paths": [
        "src/dual_engine/backend_d_status.py",
        "sidecar/src/backend-d-status.ts",
        "src/ai/ops_console.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine fifty-fifth batch A (2026-12-20): backend-D five-item status judgement (honest tiers for document generation, voice, retention/deletion, cost anomaly and chaos drill: tier, count, count label, detail branch selection and aggregate tier counts, probe failure error tier with count null) true-ported to TypeScript sole authority sidecar/src/backend-d-status.ts (IPC ops.backend_d, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/ai/ops_console.py judgement deleted, adapter only over src/dual_engine/backend_d_status.py (probes, labels, sources and user-facing detail strings stay Python; only typed facts -- presence/ready booleans, category day values, alert/anomaly/unknown counts, the cost scan system tier string and drill pass/total counts -- cross IPC, never a bot name, file path or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (91769-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/backend-d-status.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/ops_console.py",
        "src/gateway/ops_console.py"
      ],
      "wiring_status": "wired default on: backend-d status"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated overview verdict)",
      "jarvis_path": "src/dual_engine/ops_overview.py",
      "jarvis_paths": [
        "src/dual_engine/ops_overview.py",
        "sidecar/src/ops-overview.ts",
        "src/ai/ops_console.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine fifty-sixth batch A (2026-12-20): ops overview judgement (layer-0 four numbers with Python int(value or 0) quirks, total-vs-in+out token branch, audit-event output count with empty-events fallback, workflow+gate-only pending sum; aggregated inbox de-duplication within bucket then across gate/probation) true-ported to TypeScript sole authority sidecar/src/ops-overview.ts (IPC ops.overview, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/ai/ops_console.py judgement deleted, adapter only over src/dual_engine/ops_overview.py (data sources and item id/title/bot id stay Python; only typed facts -- numeric value facts, is-today booleans, system outcome/event-type strings, bucket counts and identity-encoded id codes -- cross IPC, never an item id, title, bot id or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/ops-overview.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/ops_console.py"
      ],
      "wiring_status": "wired default on: ops overview"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated summary verdict)",
      "jarvis_path": "src/dual_engine/daily_summary.py",
      "jarvis_paths": [
        "src/dual_engine/daily_summary.py",
        "sidecar/src/daily-summary.ts",
        "src/tasks/daily_summary.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine fifty-seventh batch A (2026-12-20): daily summary judgement (target-day outputs and token total with int(total or (in+out)) conversion quirks, worked-bot selection, done/blocked audit-event classification with caller blocked labels merged into the sorted unique set, human event-name selection through the owner label table capped at ten) true-ported to TypeScript sole authority sidecar/src/daily-summary.ts (IPC ops.daily_summary, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/tasks/daily_summary.py judgement deleted, adapter only over src/dual_engine/daily_summary.py (data sources, archive/scheduler, owner-text rendering and bot names stay Python; only typed facts -- is-target-day booleans, numeric value facts, identity-encoded bot codes with sort ranks, system outcome/event-type strings -- cross IPC, never a bot name, item id/title, audit principal or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/daily-summary.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/daily_summary.py"
      ],
      "wiring_status": "wired default on: daily summary"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated alert verdict)",
      "jarvis_path": "src/dual_engine/balance_alerts.py",
      "jarvis_paths": [
        "src/dual_engine/balance_alerts.py",
        "sidecar/src/balance-alerts.ts",
        "src/ai/ops_console.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine fifty-eighth batch A (2026-12-20): balance alerts judgement (usage-row spend aggregation by provider with whole-map emptying on conversion error, provider union ordering, used_ratio round(cost/cap, 4) half-even with cap/cost gates, alert threshold, pricing status, alerting count; auto-recharge flag only, never executed) true-ported to TypeScript sole authority sidecar/src/balance-alerts.ts (IPC ops.balance_alerts, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/ai/ops_console.py judgement deleted, adapter only over src/dual_engine/balance_alerts.py (ops state store, usage rows and provider names stay Python; only typed facts -- identity-encoded provider codes with sort ranks, numeric value facts for cost / spend cap / alert ratio, cost-complete truthiness boolean, auto-recharge flag -- cross IPC, never a provider name or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/balance-alerts.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/ops_console.py"
      ],
      "wiring_status": "wired default on: balance alerts"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated fusion ordering)",
      "jarvis_path": "src/dual_engine/search_fusion.py",
      "jarvis_paths": [
        "src/dual_engine/search_fusion.py",
        "sidecar/src/search-fusion.ts",
        "src/common/backend_suggest_a.py",
        "src/knowledge/vector_store.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine fifty-ninth batch A (2026-12-20): search fusion judgement (weighted reciprocal-rank fusion: vector 1/(k+rank), lexical weight/(k+rank) with weight in (0, 1], rrf_k validation, duplicate accumulation, (-score, id) ordering; plain multi-list RRF with no k validation) true-ported to TypeScript sole authority sidecar/src/search-fusion.ts (IPC search.fusion, Space envelope guard with caller Space or global_legacy bucket, fail-closed no fallback); Python src/common/backend_suggest_a.py + src/knowledge/vector_store.py judgements deleted, adapters only over src/dual_engine/search_fusion.py (chunk ids and document text stay Python; only typed facts -- identity-encoded chunk codes with sort ranks, numeric value facts for rrf_k and lexical weights -- cross IPC, never a chunk id, document text or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/search-fusion.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/backend_suggest_a.py",
        "src/knowledge/vector_store.py"
      ],
      "wiring_status": "wired default on: search fusion"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated evidence verdict)",
      "jarvis_path": "src/dual_engine/evidence_chain.py",
      "jarvis_paths": [
        "src/dual_engine/evidence_chain.py",
        "sidecar/src/evidence-chain.ts",
        "src/ai/evidence_chain.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine sixtieth batch A (2026-12-20): evidence chain judgement (source trust-tier classification by host/provider, claim guard: no valid evidence never supported, numeric value must appear verbatim in a valid excerpt, same-topic differing values conflict side by side, run status and counts) true-ported to TypeScript sole authority sidecar/src/evidence-chain.ts (IPC evidence.chain, Space envelope guard with caller Space or global_legacy bucket, fail-closed no fallback); Python src/ai/evidence_chain.py judgement deleted, adapter only over src/dual_engine/evidence_chain.py (claim text, excerpts, values, topics, URLs and ids stay Python single truth; only typed facts -- hostname without path/query/credential, provider name, per-source valid/stance/excerpt-contains-value booleans, identity-encoded topic/value codes with value sort ranks -- cross IPC, never claim or excerpt text or a credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/evidence-chain.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/evidence_chain.py"
      ],
      "wiring_status": "wired default on: evidence chain"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated chart aggregation)",
      "jarvis_path": "src/dual_engine/dashboard_analytics.py",
      "jarvis_paths": [
        "src/dual_engine/dashboard_analytics.py",
        "sidecar/src/dashboard-analytics.ts",
        "src/gateway/dashboard.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine sixty-first batch A (2026-12-20): dashboard analytics judgement (analytics window clamp 1..90 days after int() conversion, per-day audit-event buckets total/allowed/denied with state_change counted only as noise, sampled<actual truncation flag; event breakdown partition of type:outcome keys, noise exclusion, int(count or 0) conversion quirks, stable count-descending order, total_events int(or 0)) true-ported to TypeScript sole authority sidecar/src/dashboard-analytics.ts (IPC dashboard.analytics, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/gateway/dashboard.py judgement deleted, adapter only over src/dual_engine/dashboard_analytics.py (audit rows, dates and principals stay Python single truth; only typed facts -- bucket index per event, system event_type/outcome strings, breakdown key strings and numeric value facts -- cross IPC, never an audit payload, principal id or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/dashboard-analytics.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/dashboard.py"
      ],
      "wiring_status": "wired default on: dashboard analytics"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated usage grouping)",
      "jarvis_path": "src/dual_engine/usage_grouping.py",
      "jarvis_paths": [
        "src/dual_engine/usage_grouping.py",
        "sidecar/src/usage-grouping.ts",
        "src/gateway/usage_summary.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine sixty-second batch A (2026-12-20): usage grouping judgement (task-key derivation precedence correlation_task > goal_session > chat_session > correlation > unknown, cost rollup with unpriced-model collection and round(..., 6) half-even, per-task and per-bot grouping with dominant-model tie-break by name order, cost-descending order with unpriced groups sinking last, workbench-session bot attribution, per-model grouping and call counts) true-ported to TypeScript sole authority sidecar/src/usage-grouping.ts (IPC usage.grouping, Space envelope guard with explicit endpoint Space or global_legacy bucket, fail-closed no fallback); Python src/gateway/usage_summary.py + src/common/metrics_registry.py judgement deleted, adapter only over src/dual_engine/usage_grouping.py (usage rows stay Python single truth; only typed facts -- identity-encoded task/bot/model candidate codes with sort ranks, classification booleans and numeric value facts -- cross IPC, never a task id, bot id, model name, session/correlation id or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/usage-grouping.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/usage_summary.py"
      ],
      "wiring_status": "wired default on: usage grouping"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated drilldown)",
      "jarvis_path": "src/dual_engine/ledger_drilldown.py",
      "jarvis_paths": [
        "src/dual_engine/ledger_drilldown.py",
        "sidecar/src/ledger-drilldown.ts",
        "src/ai/ops_console.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine sixty-third batch A (2026-12-20): ledger drilldown judgement (bot/task/model/key filter precedence, created-at string window, total-tokens fallback int(total or (int(in or 0)+int(out or 0))), kept-row limit max(1,int(limit)) evaluated only after a kept row, kept total) true-ported to TypeScript sole authority sidecar/src/ledger-drilldown.ts (IPC ops.drilldown, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/ai/ops_console.py drilldown judgement deleted, adapter only over src/dual_engine/ledger_drilldown.py (usage rows stay Python single truth; only typed facts -- identity-encoded actor/session/correlation/model/key codes, created-at lexicographic rank and int-conversion outcome facts for token fields and limit -- cross IPC, never an actor name, session/correlation/key id, model name, timestamp or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches). CSV/JSON export rendering stays Python over the verdict.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/ledger-drilldown.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/ops_console.py"
      ],
      "wiring_status": "wired default on: ledger drilldown"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated activity view)",
      "jarvis_path": "src/dual_engine/ops_activity.py",
      "jarvis_paths": [
        "src/dual_engine/ops_activity.py",
        "sidecar/src/ops-activity.ts",
        "src/ai/ops_console.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine sixty-fourth batch A (2026-12-20): ops activity judgement (observe principal/actor/empty fallback match, state_change exclusion, 20-item cap after full scan; replay stable float(timestamp or 0) sort, correlation filter after sort, step numbers keeping sorted position) true-ported to TypeScript sole authority sidecar/src/ops-activity.ts (IPC ops.activity, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/ai/ops_console.py observe_bot/replay_task judgement deleted, adapter only over src/dual_engine/ops_activity.py (audit events, pump status and ops store stay Python single truth; only typed facts -- identity-encoded principal/actor/bot/correlation/task codes, system event_type string or non-string kind, float-conversion outcome facts -- cross IPC, never a bot id, principal/correlation id, timestamp, outcome or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/ops-activity.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/ops_console.py"
      ],
      "wiring_status": "wired default on: ops activity"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated clean verdict, export or batch decision)",
      "jarvis_path": "src/dual_engine/ops_guard.py",
      "jarvis_paths": [
        "src/dual_engine/ops_guard.py",
        "sidecar/src/ops-guard.ts",
        "src/ai/ops_console.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine sixty-fifth batch A (2026-12-20): ops guard judgement (owner-clean first forbidden key in DFS pre-order, dict key before value, only dict/list traversed; export-format str(fmt).lower()==csv else json; batch-merge max(1,int(max_batch)) clamp, flush at max_batch, empty flush no-op, one result per prompt) true-ported to TypeScript sole authority sidecar/src/ops-guard.ts (IPC ops.guard, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/ai/ops_console.py assert_owner_clean/export_drilldown/BatchMerger judgement deleted, adapter only over src/dual_engine/ops_guard.py (payload, drilldown rows, prompt queue and caller stay Python single truth; only typed facts -- identity-encoded payload key codes with forbidden key codes, system format string, queue/result counts, int(max_batch) conversion outcome -- cross IPC, never a payload key/value, prompt, result or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/ops-guard.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/ops_console.py"
      ],
      "wiring_status": "wired default on: ops guard"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated fleet view)",
      "jarvis_path": "src/dual_engine/ops_fleet.py",
      "jarvis_paths": [
        "src/dual_engine/ops_fleet.py",
        "sidecar/src/ops-fleet.ts",
        "src/ai/ops_console.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine sixty-sixth batch A (2026-12-20): ops fleet judgement (bot_id falls back to name then empty; display name falls back to bot_id; pump state falls back to paused/idle by the store paused fact; probation state falls back to promoted; probation lookup failure means promoted with no level and zero pending; row count) true-ported to TypeScript sole authority sidecar/src/ops-fleet.ts (IPC ops.fleet, Space envelope guard with global_legacy bucket, fail-closed no fallback); Python src/ai/ops_console.py fleet_view judgement deleted, adapter only over src/dual_engine/ops_fleet.py (bot records, pump status, ops store and probation lookup stay Python single truth; only typed facts -- truthiness plus identity-encoded codes of the str() forms, paused/taken-over/probation-error booleans -- cross IPC, never a bot id, bot name, pump state text, probation level/pending value, current item id or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/ops-fleet.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/ops_console.py"
      ],
      "wiring_status": "wired default on: ops fleet"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated RSS view)",
      "jarvis_path": "src/dual_engine/rss_status.py",
      "jarvis_paths": [
        "src/dual_engine/rss_status.py",
        "sidecar/src/rss-status.ts",
        "src/ai/rss_monitor.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine sixty-seventh batch A (2026-12-20): RSS view judgement (entries Space filter, descending stable sort by float(published_at or 0)/float(fetched_at or 0), rows[:max(int(limit),0)] if limit else []; status Space-filtered subscription/enabled/failing counts, first-load entry count, latest pick with title gate and published-or-fetched latest_at) true-ported to TypeScript sole authority sidecar/src/rss-status.ts (IPC rss.status, Space envelope guard under the caller's real Space, fail-closed no fallback); Python src/ai/rss_monitor.py list_entries/status judgement deleted, adapter only over src/dual_engine/rss_status.py (the subscription/entry ledger stays Python single truth; only typed facts -- identity-encoded Space/last_status codes, enabled/has-title/published-truthiness booleans, float-conversion outcome facts, int(limit) conversion outcome -- cross IPC, never an entry title, url, guid, subscription name, Space id or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/rss-status.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/rss_monitor.py"
      ],
      "wiring_status": "wired default on: rss status"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated online/offline verdict)",
      "jarvis_path": "src/dual_engine/connectivity_status.py",
      "jarvis_paths": [
        "src/dual_engine/connectivity_status.py",
        "sidecar/src/connectivity-status.ts",
        "src/ai/connectivity.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine sixty-eighth batch A (2026-12-20): connectivity judgement (probe result shaping online/method/detail-kind/int(elapsed_ms) latency; monitor cache freshness not-force/has-last/age<max_age; probe target env-host-else-default and int(env port or default) ValueError fallback) true-ported to TypeScript sole authority sidecar/src/connectivity-status.ts (IPC connectivity.status, global_legacy Space envelope guard, fail-closed no fallback); Python src/ai/connectivity.py judgement deleted, adapter only over src/dual_engine/connectivity_status.py (probe callable/TCP socket, monotonic timing, cache state, env values and exception text stay Python single truth; only typed facts -- has-probe/outcome-kind/truthiness booleans, elapsed/age/max-age float-kind facts, host truthiness, int(port) conversion outcome -- cross IPC, never a host name, port text, exception text or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/connectivity-status.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/connectivity.py"
      ],
      "wiring_status": "wired default on: connectivity status"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated params/label verdict)",
      "jarvis_path": "src/dual_engine/reasoning_params.py",
      "jarvis_paths": [
        "src/dual_engine/reasoning_params.py",
        "sidecar/src/reasoning-params.ts",
        "src/ai/reasoning_params.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine sixty-ninth batch A (2026-12-20): reasoning-depth parameter judgement (exact hard-grade gate; per-provider model-family support and parameter mapping for OpenAI/Anthropic/Google/DeepSeek/Moonshot/Ollama; compact ledger label) true-ported to TypeScript sole authority sidecar/src/reasoning-params.ts (IPC reasoning.params, global_legacy Space envelope guard, fail-closed no fallback); Python src/ai/reasoning_params.py judgement deleted, adapter only over src/dual_engine/reasoning_params.py (provider classes, request-body construction and usage accounting stay Python single truth; only typed facts -- str(value or \"\") forms of provider/model/grade, public vendor catalogue metadata -- cross IPC, never user content, a principal name or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/reasoning-params.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/reasoning_params.py"
      ],
      "wiring_status": "wired default on: reasoning params"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated pick verdict)",
      "jarvis_path": "src/dual_engine/model_pick.py",
      "jarvis_paths": [
        "src/dual_engine/model_pick.py",
        "sidecar/src/model-pick.ts",
        "src/ai/auto_pick.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine seventieth batch A (2026-12-20): auto-pick judgement (pinned grade normalising to hard; light turns picking the cheapest priced candidate, ties keeping the first, or the first candidate when none is priced; hard turns using the default/reference model with no downgrade; reference fallback to the most expensive priced candidate, else the first, else none; savings estimation round((reference-picked)*tokens/1000,6) with unknown prices never reported as zero; empty-pool verdict) true-ported to TypeScript sole authority sidecar/src/model-pick.ts (IPC model.pick, global_legacy Space envelope guard, fail-closed no fallback); Python src/ai/auto_pick.py judgement deleted, adapter only over src/dual_engine/model_pick.py (user text, difficulty grading over that text, token estimation, candidate discovery, the model config store and every model id/name stay Python single truth; only typed facts -- difficulty enum, estimated token count, per-candidate price conversion facts -- cross IPC, never user text, a model id/name, a path or a credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/model-pick.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/auto_pick.py"
      ],
      "wiring_status": "wired default on: model pick"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, record/status raise, no fabricated quality verdict)",
      "jarvis_path": "src/dual_engine/routing_quality.py",
      "jarvis_paths": [
        "src/dual_engine/routing_quality.py",
        "sidecar/src/routing-quality.ts",
        "src/ai/routing_quality.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine seventy-first batch A (2026-12-20): routing-quality judgement (light/hard bucketing; trials/successes/escalated counting with escalated never a success; estimated-savings accumulation round(...,6) with a known-turns counter so unknown prices are never reported as zero; 0.8 quality baseline with the Beta-posterior verdict from the rate-judgement core, only a credible regressed verdict stopping downgrade) true-ported to TypeScript sole authority sidecar/src/routing-quality.ts (IPC routing.quality, global_legacy Space envelope guard, fail-closed no fallback); Python src/ai/routing_quality.py judgement deleted, adapter only over src/dual_engine/routing_quality.py (quality ledger file, lock, timestamps and untouched ledger keys stay Python single truth; only typed facts -- grade-is-light/success/escalated booleans, int()/float() conversion-outcome facts -- cross IPC, never user content, a model id/name, a path or a credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/routing-quality.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/routing_quality.py"
      ],
      "wiring_status": "wired default on: routing quality"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, verify raises, no fabricated verdict)",
      "jarvis_path": "src/dual_engine/verification_verdict.py",
      "jarvis_paths": [
        "src/dual_engine/verification_verdict.py",
        "sidecar/src/verification-verdict.ts",
        "src/ai/verification.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine seventy-second batch A (2026-12-20): S78 verification verdict judgement (success-flag extraction precedence success-key truthiness else failed-key inverted else ambiguous; no-criteria verified/failed/unknown mapping; criteria explicit-failure short-circuit before matching; matched-score thresholds >=1.0 verified / >=0.7 partial / else failed; matched count int(round(score*criteria_count)) round-half-even) true-ported to TypeScript sole authority sidecar/src/verification-verdict.ts (IPC verification.verdict, global_legacy Space envelope guard, fail-closed no fallback); Python src/ai/verification.py judgement deleted, adapter only over src/dual_engine/verification_verdict.py (result/criteria/output content, execution-kernel matching, mismatch detail lines, reason text rendering and the S79 experience store stay Python single truth; only typed facts -- is-dict/has-success/success-truthiness/has-failed/failed-truthiness/has-criteria booleans, float() conversion outcome of the kernel score and the criteria count -- cross IPC, never result content, a criteria key/value, an owner name, a path or a credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/verification-verdict.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/verification.py"
      ],
      "wiring_status": "wired default on: verification verdict"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, load_registry/provider_status/build raise, no fabricated roster verdict)",
      "jarvis_path": "src/dual_engine/roster_payload.py",
      "jarvis_paths": [
        "src/dual_engine/roster_payload.py",
        "sidecar/src/roster-payload.ts",
        "src/ai/roster_payload.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine seventy-third batch A (2026-12-20): dashboard roster aggregation judgement (capability-registry kernel to display domain and layer phase to display band grouping with Python phase-number parsing incl. Unicode digit quirks; provider required-env catalogue, configured/is-mock/active-mock judgement and registered/configured counts; roster totals) true-ported to TypeScript sole authority sidecar/src/roster-payload.ts (IPC roster.payload, global_legacy Space envelope guard, fail-closed no fallback); Python src/ai/roster_payload.py judgement deleted, adapter only over src/dual_engine/roster_payload.py (registry file/YAML, employee store, provider registry and env presence reads, provider instance and all rendering stay Python single truth; only typed facts -- public kernel/provider-type strings, registry phase text, env presence booleans, honesty-mode typed fact and counts -- cross IPC, never an employee name/id, a key value, a model name, a path or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/roster-payload.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/roster_payload.py"
      ],
      "wiring_status": "wired default on: roster payload"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, available_backends/status/generate raise, no fabricated availability verdict)",
      "jarvis_path": "src/dual_engine/local_model.py",
      "jarvis_paths": [
        "src/dual_engine/local_model.py",
        "sidecar/src/local-model.ts",
        "src/ai/local_model.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine seventy-fourth batch A (2026-12-20): local small-model backend availability judgement (stub test-double always available; llama_cpp engine-missing/model-missing/available tiering; ollama probe-state to tier mapping with daemon-unreachable fallback; status total tier and ready flag; default-backend pick; generate routing empty-prompt/explicit/unknown/no-local-model verdicts) true-ported to TypeScript sole authority sidecar/src/local-model.ts (IPC local.model, global_legacy Space envelope guard, fail-closed no fallback); Python src/ai/local_model.py judgement deleted, adapter only over src/dual_engine/local_model.py (package/model-file probes, ollama daemon probe, model path/name, prompt text, probe message text and all execution stay Python single truth; only typed facts -- presence booleans, probe-state enum string, requested backend name -- cross IPC, never a model path, a model name, prompt content or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/local-model.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/local_model.py"
      ],
      "wiring_status": "wired default on: local model"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, render raises, no fabricated render verdict)",
      "jarvis_path": "src/dual_engine/status_render.py",
      "jarvis_paths": [
        "src/dual_engine/status_render.py",
        "sidecar/src/status-render.ts",
        "src/cli/status_commands.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine seventy-fifth batch A (2026-12-20): CLI status human-reading judgement (uptime decomposition and day/hour/minute/second tier with Python floor-divmod negative quirk and int(inf/nan) error kinds; per-section known/unknown mode with gateway-alive asymmetry; backup time source/encrypted label; unknown-fields presence) true-ported to TypeScript sole authority sidecar/src/status-render.ts (IPC status.render, global_legacy Space envelope guard, fail-closed no fallback); Python src/cli/status_commands.py judgement deleted, adapter only over src/dual_engine/status_render.py (status payload, rendering text, paths, pids, backup ids, diagnosis text and time/byte formatting stay Python single truth; only typed facts -- section status enum buckets, float() conversion outcomes for the two uptimes, presence booleans -- cross IPC, never a path, an id, user text or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/status-render.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/cli/status_commands.py"
      ],
      "wiring_status": "wired default on: status render"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, health calls raise, no fabricated health verdict)",
      "jarvis_path": "src/dual_engine/health_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/health_judgement.py",
        "sidecar/src/health-judgement.ts",
        "src/cli/health_commands.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine seventy-sixth batch A (2026-12-20): CLI health judgement (overall status priority unhealthy>degraded>unknown>healthy, per-status counts, readiness and unready indices, liveness from process status, process/disk probe tiering with disk 0.90 usage boundary, history hours filtering and limit slicing with Python slice semantics) true-ported to TypeScript sole authority sidecar/src/health-judgement.ts (IPC health.judgement, global_legacy Space envelope guard, fail-closed no fallback); Python src/cli/health_commands.py judgement deleted, adapter only over src/dual_engine/health_judgement.py (component registry, probe execution, messages, timestamps and rendering stay Python single truth; only typed facts -- status enum strings, probe success booleans, measured disk used fraction, history time deltas and limit -- cross IPC, never a component name, a message, a path, user text or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/health-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/cli/health_commands.py"
      ],
      "wiring_status": "wired default on: health judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, benchmark calls raise, no fabricated benchmark verdict)",
      "jarvis_path": "src/dual_engine/benchmark_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/benchmark_judgement.py",
        "sidecar/src/benchmark-judgement.ts",
        "src/cli/benchmark_commands.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine seventy-seventh batch A (2026-12-20): CLI benchmark judgement (list type/status filtering, started_at descending stable order and Python pagination slicing, compare missing order/empty error/best/fastest/winner with Python max/min nan quirk, report type filtering with average and per-type aggregation over all five types, baseline presence) true-ported to TypeScript sole authority sidecar/src/benchmark-judgement.ts (IPC benchmark.judgement, global_legacy Space envelope guard, fail-closed no fallback); Python src/cli/benchmark_commands.py judgement deleted, adapter only over src/dual_engine/benchmark_judgement.py (run registry, baseline mutation, timestamps and rendering stay Python single truth; only typed facts -- type/status enum strings, score/duration numbers, started_at code points, presence booleans and indices -- cross IPC, never a run id, a name, metrics, a description, user text or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/benchmark-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/cli/benchmark_commands.py"
      ],
      "wiring_status": "wired default on: benchmark judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, no injection, no fabricated verdict)",
      "jarvis_path": "src/dual_engine/knowledge_gate.py",
      "jarvis_paths": [
        "src/dual_engine/knowledge_gate.py",
        "sidecar/src/knowledge-gate.ts",
        "src/gateway/knowledge_context.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine seventy-ninth batch A (2026-12-20): gateway knowledge-injection gate judgement (authoritative verdict normalization, legacy union signals, score-anomaly veto, gateway score gate with Python sort/qualified filtering, env threshold parsing and zero-threshold escape) true-ported to TypeScript sole authority sidecar/src/knowledge-gate.ts (IPC knowledge.gate, global_legacy Space envelope guard, fail-closed no fallback); Python src/gateway/knowledge_context.py judgement deleted, adapter only over src/dual_engine/knowledge_gate.py (service search, Space scoping, env reading, text assembly, citation sources, logging and rendering stay Python single truth; only typed facts -- status/reason enum code points, score facts with kind tags, marker truthiness booleans, env code points and indices -- cross IPC, never the query, fragment text, a document id, user text or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/knowledge-gate.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/knowledge_context.py"
      ],
      "wiring_status": "wired default on: knowledge gate"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, checklist calls raise, no fabricated verdict)",
      "jarvis_path": "src/dual_engine/verification_checklist.py",
      "jarvis_paths": [
        "src/dual_engine/verification_checklist.py",
        "sidecar/src/verification-checklist.ts",
        "src/gateway/verification.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine eightieth batch A (2026-12-20): delivery-verification checklist judgement (seven items derived from landed evidence, manual check only filling pending and never overriding passed/failed evidence, summary counts, check action) true-ported to TypeScript sole authority sidecar/src/verification-checklist.ts (IPC verification.checklist, global_legacy Space envelope guard, fail-closed no fallback); Python src/gateway/verification.py judgement deleted, adapter only over src/dual_engine/verification_checklist.py (workflow/audit stores, chain verification execution, item labels/sources, evidence text, actor/comment rendering and timestamps stay Python single truth; only typed facts -- status enum strings, timestamp facts, event action strings, counts and indices -- cross IPC, never a run id, a step name, evidence text, the checking actor, a comment, user text or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/verification-checklist.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/verification.py"
      ],
      "wiring_status": "wired default on: verification checklist"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, gate returns unknown/blocked, no fabricated verdict)",
      "jarvis_path": "src/dual_engine/golden_gate.py",
      "jarvis_paths": [
        "src/dual_engine/golden_gate.py",
        "sidecar/src/golden-gate.ts",
        "src/evaluation/golden_gate.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine eighty-second batch A (2026-12-20): golden-regression gate normalisation judgement (bool verdict, empty/unknown shape fail-closed, no-baseline registered-unverified allow even when blocked, blocked before allowed=False, last-run blocked before last-run passed, baseline derivation, baseline-set-without-a-pass fail-closed, passed/allowed fallthrough, unknown last) true-ported to TypeScript sole authority sidecar/src/golden-gate.ts (IPC golden.gate, global_legacy Space envelope guard, fail-closed no fallback); Python src/evaluation/golden_gate.py judgement deleted, adapter only over src/dual_engine/golden_gate.py (golden ledger, status provider, shape extraction, detail/reason text and context stay Python single truth; only typed facts -- raw-kind enum, state/status enum strings, tri-state flags and presence booleans -- cross IPC, never detail/reason free text, a score, a timestamp, a case name or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/golden-gate.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/evaluation/golden_gate.py"
      ],
      "wiring_status": "wired default on: golden gate"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, no fabricated alert or recovery)",
      "jarvis_path": "src/dual_engine/alert_rule.py",
      "jarvis_paths": [
        "src/dual_engine/alert_rule.py",
        "sidecar/src/alert-rule.ts",
        "src/observability/alerts/models.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine eighty-third batch A (2026-12-20): metric alert-rule judgement (threshold operator truth table gt/gte/lt/lte/eq/ne with unknown operator -> null, enabled gate, batch transitions -- missing metric skips with no auto-resolve, new breach dispatches and enters history, sustained breach only refreshes, recovered/disabled/unknown-operator auto-resolves only with store present and alert firing) true-ported to TypeScript sole authority sidecar/src/alert-rule.ts (IPC alert.rule, global_legacy Space envelope guard, fail-closed no fallback); Python src/observability/alerts/models.py judgement deleted, adapter only over src/dual_engine/alert_rule.py (rule registry, alert construction with name/metric/message/tags, alert store and notification dispatch stay Python single truth; only typed facts -- operator enum string, numeric threshold/current facts, enabled/metric-present/already-firing/store-present booleans -- cross IPC, never a rule id, name, metric name, message text, tag, receiver or credential). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/alert-rule.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/observability/alerts/models.py"
      ],
      "wiring_status": "wired default on: alert rule"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, no fabricated proof or verification pass)",
      "jarvis_path": "src/dual_engine/deletion_proof.py",
      "jarvis_paths": [
        "src/dual_engine/deletion_proof.py",
        "sidecar/src/deletion-proof.ts",
        "src/reliability/deletion_proof.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine eighty-fourth batch A (2026-12-20): deletion-receipt judgement: residual tiering (unknown when the residual map is absent or any category is unmeasured, present when any measured category is positive, zero otherwise, irrecoverable claim only on residual zero), verification reason aggregation in fixed order (schema, digest, Space binding, principal binding, audit event presence/lookup/digest/proof-id/hash), status aggregation (proof filtering, per-tier counts, latest tier) true-ported to TypeScript sole authority sidecar/src/deletion-proof.ts (IPC deletion.proof, global_legacy Space envelope guard, fail-closed no fallback); Python src/reliability/deletion_proof.py judgement deleted, adapter only over src/dual_engine/deletion_proof.py (proof construction, canonical-JSON digesting, audit ledger write/lookup/query and return shaping stay Python single truth; only typed facts -- schema string, residual value facts, digest/binding/audit match booleans, audit action/tier enum strings -- cross IPC, never a proof id, digest, audit event id/hash, Space id, principal, actor/source text, count or retained note). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/deletion-proof.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/reliability/deletion_proof.py"
      ],
      "wiring_status": "wired default on: deletion proof"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, record construction and window queries raise, no fabricated deadline or all-clear)",
      "jarvis_path": "src/dual_engine/breach_window.py",
      "jarvis_paths": [
        "src/dual_engine/breach_window.py",
        "sidecar/src/breach-window.ts",
        "src/compliance/breach.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine eighty-fifth batch A (2026-12-20): breach notification judgement: deadline derivation (unset 0.0 sentinel including False and -0.0 computes detected_at plus the framework window, GDPR 72 hours / HIPAA 60 days; explicit deadline kept untouched), window membership (unknown breach outside, known breach inside only while now < notification_deadline strictly) true-ported to TypeScript sole authority sidecar/src/breach-window.ts (IPC breach.window, global_legacy Space envelope guard, fail-closed no fallback); Python src/compliance/breach.py judgement deleted, adapter only over src/dual_engine/breach_window.py (breach records and manager tables stay Python single truth; only typed facts -- detected_at / notification_deadline / window_seconds / now numeric facts and a found boolean -- cross IPC, never a breach id, description, data/PHI category, subject count or officer text). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/breach-window.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/compliance/breach.py"
      ],
      "wiring_status": "wired default on: breach window"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, transitions and recovery raise, no fabricated state)",
      "jarvis_path": "src/dual_engine/selfupgrade_state.py",
      "jarvis_paths": [
        "src/dual_engine/selfupgrade_state.py",
        "sidecar/src/selfupgrade-state.ts",
        "src/selfupgrade/state.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine eighty-sixth batch A (2026-12-20): self-upgrade state-machine judgement: twelve known states / six transient states, crash recovery counts one failure for a transient snapshot, failure increments the consecutive-failure counter and locks at the cap (LOCKED at or past it, FAILED below, journal event follows), success DONE cleared, unlock requires a reason and lands IDLE cleared, enter refuses unknown states true-ported to TypeScript sole authority sidecar/src/selfupgrade-state.ts (IPC selfupgrade.state, global_legacy Space envelope guard, fail-closed no fallback); Python src/selfupgrade/state.py judgement deleted, adapter only over src/dual_engine/selfupgrade_state.py (snapshot persistence, history, journal and known-good records stay Python single truth; only typed facts -- state enum string, consecutive-failure/cap numeric facts, detail/reason presence booleans -- cross IPC, never an attempt id, last-error/detail/reason text, history entry or path). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/selfupgrade-state.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/selfupgrade/state.py"
      ],
      "wiring_status": "wired default on: selfupgrade state"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, pruning raises and deletes nothing)",
      "jarvis_path": "src/dual_engine/backup_retention.py",
      "jarvis_paths": [
        "src/dual_engine/backup_retention.py",
        "sidecar/src/backup-retention.ts",
        "src/backup/backup_manager.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine eighty-seventh batch A (2026-12-20): backup retention judgement: only completed/verified backups judged, sorted oldest first by timestamp with CPython timsort semantics nan included, count-based retention removes the oldest excess past the cap, time-based removes backups strictly older than now minus max_age_days, both unions the two, an unknown policy type removes nothing, always_keep_full spares the newest full archive true-ported to TypeScript sole authority sidecar/src/backup-retention.ts (IPC backup.retention, global_legacy Space envelope guard, fail-closed no fallback); Python src/backup/backup_manager.py judgement deleted, adapter only over src/dual_engine/backup_retention.py (backup registry, metadata, files and deletion stay Python single truth; only typed facts -- status/backup-type/policy enum strings, timestamp/cap/age/now numeric facts with string/list/tuple timestamps as kind+batch rank, always-keep-full boolean -- cross IPC, never a backup id, file path, checksum, description or parent id). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/backup-retention.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/backup/backup_manager.py"
      ],
      "wiring_status": "wired default on: backup retention"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, add/delete/clear/summary raise)",
      "jarvis_path": "src/dual_engine/decision_twin.py",
      "jarvis_paths": [
        "src/dual_engine/decision_twin.py",
        "sidecar/src/decision-twin.ts",
        "src/ai/decision_twin.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine eighty-eighth batch A (2026-12-20): decision-twin entry judgement: add gate order consent exactly True, then known kind set, then non-empty stripped entry, then 500-char cap; delete by id match with clear-key only when emptied; clear count; summary three-kind counts with unknown kinds in total only and unhashable stored kind refusing true-ported to TypeScript sole authority sidecar/src/decision-twin.ts (IPC decision.twin, real Space or global_legacy envelope guard, fail-closed no fallback); Python src/ai/decision_twin.py judgement deleted, adapter only over src/dual_engine/decision_twin.py (memory-kernel ledger rows stay Python single truth; only typed facts -- consent-is-true boolean, kind enum fact, stripped entry length, per-row kind enum facts and id-match booleans -- cross IPC, never entry text, an entry id or relationship content). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/decision-twin.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/decision_twin.py"
      ],
      "wiring_status": "wired default on: decision twin"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, judged operations raise)",
      "jarvis_path": "src/dual_engine/working_memory.py",
      "jarvis_paths": [
        "src/dual_engine/working_memory.py",
        "sidecar/src/working-memory.ts",
        "src/ai/memory/working_memory.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine eighty-ninth batch A (2026-12-20): working-memory judgement: priority weights / initial activation / decay-rate tables, add capacity eviction order (clear below-threshold non-critical, then force-evict lowest weight*activation with critical protection), decay amount with critical reprieve floor, active threshold filter + weight*activation sort + limit slice, focus/defocus/refresh/chunk activation boosts with caps, promote only to a strictly higher weight, maintenance rehearsal refreshing critical/high only, stats distributions / average / utilization rounding true-ported to TypeScript sole authority sidecar/src/working-memory.ts (IPC working.memory, global_legacy envelope guard, fail-closed no fallback); Python src/ai/memory/working_memory.py judgement deleted, adapter only over src/dual_engine/working_memory.py (items stay Python single truth; only typed facts -- priority enum facts, activation / decay-rate / capacity / threshold / duration numeric facts, group indices and match booleans -- cross IPC, never content, an item id, a tag, a type name or a source). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/working-memory.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/memory/working_memory.py"
      ],
      "wiring_status": "wired default on: working memory"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, judged operations raise)",
      "jarvis_path": "src/dual_engine/golden_regression.py",
      "jarvis_paths": [
        "src/dual_engine/golden_regression.py",
        "sidecar/src/golden-regression.ts",
        "src/evaluation/golden_regression.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine ninetieth batch A (2026-12-20): golden-regression judgement: case-set validation order, status baseline-score typing with blocked/reasons recompute, run verdict (missing outputs, scorer unavailable/failed, invalid score, weighted score, must-pass failures, regression against baseline minus tolerance, no-baseline, blocked and baseline eligibility), generation-failure verdict, baseline-setting eligibility, provider presence/mock and empty-answer refusal true-ported to TypeScript sole authority sidecar/src/golden-regression.ts (IPC golden.regression, global_legacy envelope guard, fail-closed no fallback); Python src/evaluation/golden_regression.py judgement deleted, adapter only over src/dual_engine/golden_regression.py (case set, outputs, scorer and ledger stay Python single truth; only typed facts -- metric enum facts, id group indices, numeric facts, must-pass/presence/match booleans -- cross IPC, never a prompt, reference, regex, output, model name or ledger text). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/golden-regression.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/evaluation/golden_regression.py"
      ],
      "wiring_status": "wired default on: golden regression"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, no request sent, manual-entry failure)",
      "jarvis_path": "src/dual_engine/model_discovery.py",
      "jarvis_paths": [
        "src/dual_engine/model_discovery.py",
        "sidecar/src/model-discovery.ts",
        "src/ai/model_discovery.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine ninety-first batch A (2026-12-20): model-list discovery judgement: request-target path selection per provider (ollama /api/tags, anthropic/google/OpenAI-compatible version-suffix rules), auth header-name selection, timeout clamp, failure reason/detail selection including rejected-target class-B special detail, HTTP status classification, response shape and item parsing (google methods filter and models/ prefix strip, ollama name|model, generic id), dedup preserving order, empty-list verdict ollama local_model_missing vs unsupported true-ported to TypeScript sole authority sidecar/src/model-discovery.ts (IPC model.discovery, global_legacy envelope guard, fail-closed no fallback); Python src/ai/model_discovery.py judgement deleted, adapter only over src/dual_engine/model_discovery.py (base URL, API key, HTTP request, target safety check, provider normalisation, upstream-error classifier and failure texts stay Python single truth; only typed facts -- provider enum, base suffix match booleans, key presence, status code, item shape/presence/match booleans and dedup group indices -- cross IPC, never a base URL, a model name, a key or response text). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/model-discovery.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/model_discovery.py"
      ],
      "wiring_status": "wired default on: model discovery"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, ok=False/layout=invalid)",
      "jarvis_path": "src/dual_engine/separation_audit.py",
      "jarvis_paths": [
        "src/dual_engine/separation_audit.py",
        "sidecar/src/separation-audit.ts",
        "src/upgrade/separation.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine ninety-second batch A (2026-12-21): program/data separation judgement: data dir equal to or containing the program dir invalid, data inside portable only when protected_paths covers it otherwise invalid, data outside separated, state/backup inside likewise need protected coverage (absent skipped), layout from data check only, ok requires every check, check order data/state/backup true-ported to TypeScript sole authority sidecar/src/separation-audit.ts (IPC upgrade.separation, global_legacy envelope guard, fail-closed no fallback); Python src/upgrade/separation.py judgement deleted, adapter only over src/dual_engine/separation_audit.py (path resolution, relative-path/protected-glob facts via wcmatch sole authority and detail texts stay Python single truth; only typed facts -- equality/containment/presence/protected booleans -- cross IPC, never a path, relative path or protected pattern). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/separation-audit.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/upgrade/separation.py"
      ],
      "wiring_status": "wired default on: program/data separation audit"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed with FrontendContractError)",
      "jarvis_path": "src/dual_engine/console_contract.py",
      "jarvis_paths": [
        "src/dual_engine/console_contract.py",
        "sidecar/src/console-contract.ts",
        "src/upgrade/console_contract.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine ninety-third batch A (2026-12-21): frontend/backend contract stamp judgement: build_stamp signs each present surface and refuses when both empty, verify order index/mirror/stamp/schema/declared-vs-backend/console surface/declared-absent/ui2 surface/unsigned ui2/version-last, health running contract, installed applicability and entry selection true-ported to TypeScript sole authority sidecar/src/console-contract.ts (IPC upgrade.console_contract, global_legacy envelope guard, fail-closed no fallback); Python src/upgrade/console_contract.py judgement deleted, adapter only over src/dual_engine/console_contract.py (file/zip IO, SHA256 fingerprints, ast backend-contract extraction, stamp parsing and message texts stay Python single truth; only typed facts -- presence/equality/match booleans and entry-kind enums -- cross IPC, never a path, fingerprint, contract version, release version or stamp text). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/console-contract.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/upgrade/console_contract.py"
      ],
      "wiring_status": "wired default on: frontend/backend contract stamp judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed with RuntimeError)",
      "jarvis_path": "src/dual_engine/selfmod_evidence.py",
      "jarvis_paths": [
        "src/dual_engine/selfmod_evidence.py",
        "sidecar/src/selfmod-evidence.ts",
        "src/selfmod/evidence.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine ninety-fourth batch A (2026-12-21): self-evolution evidence validation judgement (required fields, schema/result/stage enums, edits, fifteen G0-G14 gates in order with status/reason, test exit_code, test/promote approvals, rollback command, diff/content hashes; problem order and checked-field count verbatim, malformed-approvals AttributeError crash shapes as codes) true-ported to TypeScript sole authority sidecar/src/selfmod-evidence.ts (IPC selfmod.evidence, global_legacy envelope guard, fail-closed no fallback); Python src/selfmod/evidence.py judgement deleted, adapter only over src/dual_engine/selfmod_evidence.py (hash computation, document build/write/read and message texts stay Python single truth; only typed facts -- missing-field name enums, enum kinds and presence/match booleans -- cross IPC, never diff text, a proposal id, an approver, a gate reason, a path or a timestamp). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/selfmod-evidence.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/selfmod/evidence.py"
      ],
      "wiring_status": "wired default on: self-evolution evidence validation judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed with RuntimeError)",
      "jarvis_path": "src/dual_engine/subtitle_segments.py",
      "jarvis_paths": [
        "src/dual_engine/subtitle_segments.py",
        "sidecar/src/subtitle-segments.ts",
        "src/voice/subtitles.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine ninety-fifth batch A (2026-12-21): subtitle segment cleaning judgement (empty-text skip before time validation, field conversion error order, 0 <= start < end validity, stable (start, end) sort with Python tuple/NaN order, speaker label number, millisecond round-half-even with NaN/infinity failure shapes) true-ported to TypeScript sole authority sidecar/src/subtitle-segments.ts (IPC voice.subtitle_segments, global_legacy envelope guard, fail-closed no fallback); Python src/voice/subtitles.py judgement deleted, adapter only over src/dual_engine/subtitle_segments.py (segment extraction, subtitle text, pysubs2 serialization and message texts stay Python single truth; only typed facts -- text presence, time values with nan/inf kinds, conversion-error markers, speaker integer -- cross IPC, never subtitle text). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/subtitle-segments.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/voice/subtitles.py"
      ],
      "wiring_status": "wired default on: subtitle segment cleaning judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed with RuntimeError)",
      "jarvis_path": "src/dual_engine/safe_name.py",
      "jarvis_paths": [
        "src/dual_engine/safe_name.py",
        "sidecar/src/safe-name.ts",
        "src/common/safe_name.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine ninety-sixth batch A (2026-12-21): export file-name sanitization judgement (leading/trailing Python-whitespace strip, non-allowed run collapse to one dash, leading/trailing dot/dash strip, 120-codepoint truncation, empty-name fallback, Windows reserved first-segment guard) true-ported to TypeScript sole authority sidecar/src/safe-name.ts (IPC export.safe_name, global_legacy envelope guard, fail-closed no fallback); Python src/common/safe_name.py judgement deleted, adapter only over src/dual_engine/safe_name.py (the file name itself, fallback text and export packaging stay Python single truth; only typed facts -- per-codepoint class, reserved-symbol code, guard flag -- cross IPC, never the name or fallback). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/safe-name.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/safe_name.py"
      ],
      "wiring_status": "wired default on: export file-name sanitization judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed with RuntimeError)",
      "jarvis_path": "src/dual_engine/notify_shorten.py",
      "jarvis_paths": [
        "src/dual_engine/notify_shorten.py",
        "sidecar/src/notify-shorten.ts",
        "src/tasks/notify_text.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine ninety-seventh batch A (2026-12-21): notification text shortening judgement (Python-whitespace split collapse to single spaces, whole-value return at or under the limit, limit-1 truncation with trailing-space strip and ellipsis, zero/negative limit slice quirks, float/other limit TypeError order) true-ported to TypeScript sole authority sidecar/src/notify-shorten.ts (IPC notify.shorten, global_legacy envelope guard, fail-closed no fallback); Python src/tasks/notify_text.py judgement deleted, adapter only over src/dual_engine/notify_shorten.py (the notification text itself and push delivery stay Python single truth; only typed facts -- per-codepoint whitespace class, limit kind/value -- cross IPC, never the text). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/notify-shorten.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/notify_text.py"
      ],
      "wiring_status": "wired default on: notification text shortening judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed with RuntimeError)",
      "jarvis_path": "src/dual_engine/briefing_speech.py",
      "jarvis_paths": [
        "src/dual_engine/briefing_speech.py",
        "sidecar/src/briefing-speech.ts",
        "src/tasks/briefing_speech.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine ninety-eighth batch A (2026-12-21): briefing read-aloud cleaning/chunking judgement (markdown link label kept, URL removal, line-start list-marker removal, markdown mark removal, whitespace collapse/strip, sentence punctuation split, max_chars hard-cut/packing, float/other max TypeError order; max<1 old infinite loop guarded fail-closed) true-ported to TypeScript sole authority sidecar/src/briefing-speech.ts (IPC briefing.speech, global_legacy envelope guard, fail-closed no fallback); Python src/tasks/briefing_speech.py judgement deleted, adapter only over src/dual_engine/briefing_speech.py (the briefing text itself, TTS synthesis and broadcast state stay Python single truth; only typed facts -- per-codepoint class, max kind/value -- cross IPC, never the text). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/briefing-speech.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/briefing_speech.py"
      ],
      "wiring_status": "wired default on: briefing read-aloud cleaning/chunking judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed with RuntimeError)",
      "jarvis_path": "src/dual_engine/assignment_select.py",
      "jarvis_paths": [
        "src/dual_engine/assignment_select.py",
        "sidecar/src/assignment-select.ts",
        "src/ai/orchestration.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine hundredth batch A (2026-12-21): member assignment selection judgement (hidden-pool filter, preassigned kept / preassigned-not-in-pool refused without reassignment, required-skill direct match, task-type job-keyword direct match, single direct hit, Lead chooser stage, reputation-minus-load scoring with order/id tie-break and per-round load accumulation, substitute-on-failure pick, reason codes, old weird-type error order) true-ported to TypeScript sole authority sidecar/src/assignment-select.ts (IPC assignment.select, global_legacy envelope guard, fail-closed no fallback); Python src/ai/orchestration.py judgement deleted, adapter only over src/dual_engine/assignment_select.py (task/member records, the Lead chooser callback and metadata writes stay Python; only typed facts -- member/task indices, identity-encoded bot codes with sort ranks (bot ids never cross IPC), job/skills/required-skill/task-type strings, numeric kind/value facts -- cross IPC; two-phase plan/select chooser seam). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/assignment-select.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/orchestration.py"
      ],
      "wiring_status": "wired default on: member assignment selection judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed with RuntimeError)",
      "jarvis_path": "src/dual_engine/aggregate_result.py",
      "jarvis_paths": [
        "src/dual_engine/aggregate_result.py",
        "sidecar/src/aggregate-result.ts",
        "src/ai/orchestration.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 101st batch A (2026-12-21): orchestration aggregate judgement (per-task completed / cancelled-skipped / failed status, outcome counts, overall completed / failed / partial verdict, per-label and total usage int() conversion, old weird-type error order) true-ported to TypeScript sole authority sidecar/src/aggregate-result.ts (IPC orchestration.aggregate, global_legacy envelope guard, fail-closed no fallback); Python src/ai/orchestration.py aggregate judgement deleted, adapter only over src/dual_engine/aggregate_result.py (task records, goal text, outputs, errors, model names and the by_label table stay Python; only typed facts -- completed/cancelled booleans, metadata/label/usage shape and error markers, numeric kind/value facts -- cross IPC). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/aggregate-result.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/orchestration.py"
      ],
      "wiring_status": "wired default on: orchestration aggregate judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed with RuntimeError)",
      "jarvis_path": "src/dual_engine/skill_usage.py",
      "jarvis_paths": [
        "src/dual_engine/skill_usage.py",
        "sidecar/src/skill-usage.ts",
        "src/gateway/skill_library.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 102nd batch A (2026-12-21): skill usage aggregation judgement (audit-row start / finish / approval_requested counts, ok / failed split, last_run_at / last_status conditional update, unknown-event zero buckets, empty-skill and malformed-line skips, old non-dict row error order, -runs_started / skill_id sort and totals) true-ported to TypeScript sole authority sidecar/src/skill-usage.ts (IPC skill.usage, global_legacy envelope guard, fail-closed no fallback); Python src/gateway/skill_library.py usage_stats judgement deleted, adapter only over src/dual_engine/skill_usage.py (audit files, skill ids, skill names and status text stay Python; only typed facts -- row kind, opaque skill index and sort rank, event category, status_ok boolean, ts sort rank -- cross IPC). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/skill-usage.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/skill_library.py"
      ],
      "wiring_status": "wired default on: skill usage aggregation judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed with RuntimeError)",
      "jarvis_path": "src/dual_engine/skill_manifest.py",
      "jarvis_paths": [
        "src/dual_engine/skill_manifest.py",
        "sidecar/src/skill-manifest.ts",
        "src/gateway/skill_manifest.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 103rd batch A (2026-12-21): skill permission-manifest judgement (canonical vocabulary check, files/accounts/network access-alias mapping, file-path and network-host rejection order, dedupe + sort, high-risk requires_approval subset, stored declared legacy ordering, install-time approval gate) true-ported to TypeScript sole authority sidecar/src/skill-manifest.ts (IPC skill.manifest, global_legacy envelope guard, fail-closed no fallback); Python src/gateway/skill_manifest.py judgement deleted, adapter only over src/dual_engine/skill_manifest.py (declaration document, file paths, account providers and network hosts stay Python; only typed facts -- declared permission vocabulary strings, access categories, path absolute/dotdot facts, host scheme/slash/at/space facts, declared-row identity indices and sort ranks, requires count and confirmed boolean -- cross IPC; jsonschema structural validation stays with the mature library in the adapter; permission vocabulary mirrors permission_center CATEGORIES in the TS core, pinned equal by tests). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/skill-manifest.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/skill_manifest.py"
      ],
      "wiring_status": "wired default on: skill permission-manifest judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed with RuntimeError)",
      "jarvis_path": "src/dual_engine/economy_billing.py",
      "jarvis_paths": [
        "src/dual_engine/economy_billing.py",
        "sidecar/src/economy-billing.ts",
        "src/ai/economy.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 104th batch A (2026-12-21): economy judgement (BudgetEngine two-phase reservation and block freeze, BillingEngine pricing with cache-ratio prefix table, dict/float price forms, unknown price is None, usage-report rounding and totals, EconomyEngine execute flow) true-ported to TypeScript sole authority sidecar/src/economy-billing.ts (IPC economy.billing, global_legacy envelope guard, fail-closed no fallback); Python src/ai/economy.py judgement deleted, adapter only over src/dual_engine/economy_billing.py (reservation table, usage aggregates, price table and model names stay Python; only typed facts -- numeric conversion outcomes, cache-prefix hit booleans, price-entry numbers, aggregate-row numbers -- cross IPC; model names, reservation ids and message text refill locally; cache prefix strings mirror the TS table for fact extraction, pinned equal by tests). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/economy-billing.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/economy.py"
      ],
      "wiring_status": "wired default on: economy billing judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed)",
      "jarvis_path": "src/dual_engine/usage_report.py",
      "jarvis_paths": [
        "src/dual_engine/usage_report.py",
        "sidecar/src/usage-report.ts",
        "src/gateway/usage_summary.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 105th batch A (2026-12-21): usage-report assembly judgement (previous-window filter, daily/monthly bucketing and order, aggregates, compare deltas, daily average, 30-day forecast rounding with Python Neumaier sum, allocation shares, saving-tip conditions) true-ported to TypeScript sole authority sidecar/src/usage-report.ts (IPC usage.report, global_legacy envelope guard, fail-closed no fallback); Python src/gateway/usage_summary.py get_report judgement deleted, adapter only over src/dual_engine/usage_report.py (usage rows stay Python; only typed facts -- usage-grouping event facts, day/month codes with sort ranks, previous-window created-at rank -- cross IPC; bot ids, model names, dates and tip text refill locally; rollup/grouping/forecast judgement composed from the existing usage-grouping/series-forecast cores, not copied). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/usage-report.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/usage_summary.py"
      ],
      "wiring_status": "wired default on: usage report assembly judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed)",
      "jarvis_path": "src/dual_engine/forecast_presentation.py",
      "jarvis_paths": [
        "src/dual_engine/forecast_presentation.py",
        "sidecar/src/forecast-presentation.ts",
        "src/common/metrics_registry.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 106th batch A (2026-12-21): forecast presentation judgement (insufficient-sample honesty, forecaster-unavailable honesty, residual-sigma prediction interval, half-even rounding) true-ported to TypeScript sole authority sidecar/src/forecast-presentation.ts (IPC forecast.presentation, global_legacy envelope guard, fail-closed no fallback); Python src/common/metrics_registry.py forecast_presentation judgement deleted, adapter only over src/dual_engine/forecast_presentation.py (series rows stay Python; only typed facts -- numeric series facts, injected-forecaster result facts -- cross IPC; label and trend refill locally; least-squares forecast judgement composed from the existing series-forecast core, not copied). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/forecast-presentation.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/metrics_registry.py"
      ],
      "wiring_status": "wired default on: forecast presentation judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed)",
      "jarvis_path": "src/dual_engine/scenario_defaults.py",
      "jarvis_paths": [
        "src/dual_engine/scenario_defaults.py",
        "sidecar/src/scenario-defaults.ts",
        "src/common/metrics_registry.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 107th batch A (2026-12-21): scenario-defaults judgement (unit cost from known spend per completed task, lead days/sigma from cycle percentiles, defect rate from terminal tasks, volatility as daily-cost coefficient of variation, no-basis fields honestly None, half-even rounding) true-ported to TypeScript sole authority sidecar/src/scenario-defaults.ts (IPC metrics.scenario_defaults, global_legacy envelope guard, fail-closed no fallback); Python src/common/metrics_registry.py scenario_defaults judgement deleted, adapter only over src/dual_engine/scenario_defaults.py (ledger rows stay Python; only typed aggregate facts -- counts and numeric bucket facts -- cross IPC; assumption text refills locally). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/scenario-defaults.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/metrics_registry.py"
      ],
      "wiring_status": "wired default on: scenario defaults judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed)",
      "jarvis_path": "src/dual_engine/anomaly_thresholds.py",
      "jarvis_paths": [
        "src/dual_engine/anomaly_thresholds.py",
        "sidecar/src/anomaly-thresholds.ts",
        "src/common/metrics_registry.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 108th batch A (2026-12-21): anomaly-thresholds judgement (daily known-cost anomaly needs >= 7 days, threshold max(p90, 2 x p50) strictly-over flagging, completed-cycle over-p90 count, employee-load open at-or-over max(5, 2 x median) unrounded, insufficient samples honest, half-even rounding) true-ported to TypeScript sole authority sidecar/src/anomaly-thresholds.ts (IPC metrics.anomaly_thresholds, global_legacy envelope guard, fail-closed no fallback); Python src/common/metrics_registry.py _anomalies judgement deleted, adapter only over src/dual_engine/anomaly_thresholds.py (ledger rows stay Python; only typed numeric facts and numpy percentile outcome facts cross IPC; dates and assignee ids refill locally by index). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/anomaly-thresholds.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/metrics_registry.py"
      ],
      "wiring_status": "wired default on: anomaly thresholds judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no verdict fabricated)",
      "jarvis_path": "src/dual_engine/task_dimensions.py",
      "jarvis_paths": [
        "src/dual_engine/task_dimensions.py",
        "sidecar/src/task-dimensions.ts",
        "src/common/metrics_registry.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 109th batch A (2026-12-21): task-dimensions judgement (terminal-basis completion rate with null rate when no terminal tasks, completed-cycle sample/exclusions with p50/p90 from the numpy percentile authority and mean hours, status distribution, per-assignee/per-Space groups in sorted order, half-even rounding) true-ported to TypeScript sole authority sidecar/src/task-dimensions.ts (IPC metrics.task_dimensions, global_legacy envelope guard, fail-closed no fallback); Python src/common/metrics_registry.py _completion/_cycle_stats/task_dimension_aggregate judgement deleted, adapters only over src/dual_engine/task_dimensions.py (ledger rows stay Python; only typed facts -- status category codes, opaque status/assignee/Space indices with sort ranks, cycle hours, percentile outcome facts -- cross IPC; strings refill locally by index). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/task-dimensions.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/metrics_registry.py"
      ],
      "wiring_status": "wired default on: task dimensions judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no verdict fabricated)",
      "jarvis_path": "src/dual_engine/usage_spend.py",
      "jarvis_paths": [
        "src/dual_engine/usage_spend.py",
        "sidecar/src/usage-spend.ts",
        "src/common/metrics_registry.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 110th batch A (2026-12-21): usage-spend judgement (spend bucket known-part with unpriced rows never zero-filled, daily/ISO-week/monthly buckets plus all-rows total, per-model cost share with unknown-price null share, per-employee load with usage rollup, half-even rounding, Python sum() Neumaier compensated total, CPython timsort model order) true-ported to TypeScript sole authority sidecar/src/usage-spend.ts (IPC metrics.usage_spend, global_legacy envelope guard, fail-closed no fallback); Python src/common/metrics_registry.py _spend_bucket/_usage_spend/_model_share/_employee_load judgement deleted, adapters only over src/dual_engine/usage_spend.py (ledger rows stay Python; only typed facts -- per-row cost/token conversion outcomes, opaque day/week/month/model/assignee indices with sort ranks, task status category booleans -- cross IPC; strings refill locally by index). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/usage-spend.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/metrics_registry.py"
      ],
      "wiring_status": "wired default on: usage spend judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no verdict fabricated)",
      "jarvis_path": "src/dual_engine/evaluation_aggregate.py",
      "jarvis_paths": [
        "src/dual_engine/evaluation_aggregate.py",
        "sidecar/src/evaluation-aggregate.ts",
        "src/evaluation/metrics.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 111th batch A (2026-12-21): evaluation-aggregate judgement (simplified METEOR unigram match/fragment penalty, CostMetrics total/cost/tokens-per-second, MetricAggregator mean/sample std-dev/confidence interval/summary/all-metrics, Python sum() Neumaier compensated summation state machine, exact integer arithmetic, int/int true division correctly rounded) true-ported to TypeScript sole authority sidecar/src/evaluation-aggregate.ts (IPC evaluation.aggregate, global_legacy envelope guard, fail-closed no fallback); Python src/evaluation/metrics.py meteor_score/CostMetrics.compute/MetricAggregator judgement deleted, adapters only over src/dual_engine/evaluation_aggregate.py (aggregator state stays Python; only typed facts -- token identity codes, numeric operand facts, percentile outcome facts from the numpy authority -- cross IPC; metric names refill locally by index). BLEU/ROUGE stay with sacrebleu/rouge-score mature authorities, percentile stays with numpy, toxicity/bias/harmful keyword heuristics not moved (sensitive-content surface). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches beyond 19 cases within 4 ulp from C pow vs correctly rounded JS power, registered deviation).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/evaluation-aggregate.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/evaluation/metrics.py"
      ],
      "wiring_status": "wired default on: evaluation aggregate judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no verdict fabricated)",
      "jarvis_path": "src/dual_engine/memory_sleep.py",
      "jarvis_paths": [
        "src/dual_engine/memory_sleep.py",
        "sidecar/src/memory-sleep.ts",
        "src/kernels/memory/sleep.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 112th batch A (2026-12-21): memory-sleep near-duplicate clustering judgement (threshold type/range fail-closed, empty texts never participate, cosine at or above threshold union-find, clusters of two or more ascending in first-seen group order) true-ported to TypeScript sole authority sidecar/src/memory-sleep.ts (IPC memory.sleep, global_legacy envelope guard, fail-closed no fallback); Python src/kernels/memory/sleep.py duplicate_clusters judgement deleted, adapter only over src/dual_engine/memory_sleep.py (tokenisation regex authority and cosine numpy authority stay Python fact extraction; only typed facts -- threshold kind/value, token presence, pairwise cosine outcomes -- cross IPC; memory text and tokens never cross). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/memory-sleep.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/kernels/memory/sleep.py"
      ],
      "wiring_status": "wired default on: memory sleep clustering judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no verdict fabricated)",
      "jarvis_path": "src/dual_engine/death_diagnosis.py",
      "jarvis_paths": [
        "src/dual_engine/death_diagnosis.py",
        "sidecar/src/death-diagnosis.ts",
        "src/observability/death_report.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 113th batch A (2026-12-21): death-diagnosis judgement (spawn/planned/clean-exit/signal SIGKILL-known/probable-OOM/unknown, SIGBUS, SIGTERM, other-signal and nonzero-exit log-evidence branches, vanished probable-OOM/unlocated, located/confidence and evidence/follow-up selection, death-kind derivation priority) true-ported to TypeScript sole authority sidecar/src/death-diagnosis.ts (IPC death.diagnosis, global_legacy envelope guard, fail-closed no fallback); Python src/observability/death_report.py diagnose/_derive_death_kind judgement deleted, adapters only over src/dual_engine/death_diagnosis.py (log error-line text extraction stays Python; only typed facts -- death-kind category, presence booleans, exit/signal/RSS numeric facts, base-evidence codes, error-line presence state -- cross IPC; reason/killed_by/spawn_error/log text never cross). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/death-diagnosis.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/observability/death_report.py"
      ],
      "wiring_status": "wired default on: death diagnosis judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no verdict fabricated)",
      "jarvis_path": "src/dual_engine/teach_draft.py",
      "jarvis_paths": [
        "src/dual_engine/teach_draft.py",
        "sidecar/src/teach-draft.ts",
        "src/tasks/teach.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 114th batch A (2026-12-21): teach-draft judgement (mouse_move interval/distance merging, adjacent wait merging with stats, typing-run step formation with forced manual-input/approval, pure-move no-step, per-kind step formation, risky key judgement, empty/too-many-steps gates, draft risk selection order) true-ported to TypeScript sole authority sidecar/src/teach-draft.ts (IPC teach.draft, global_legacy envelope guard, fail-closed no fallback); Python src/tasks/teach.py filter_events/summarize_events/draft_risks judgement deleted, adapters only over src/dual_engine/teach_draft.py (redaction stays Python and runs before extraction; only typed facts -- kind categories, numeric conversion outcomes, presence booleans, risky-key and title containment outcomes -- cross IPC; event bodies/typed text/urls/labels/keys/titles never cross). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/teach-draft.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/teach.py"
      ],
      "wiring_status": "wired default on: teach draft judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no verdict fabricated)",
      "jarvis_path": "src/dual_engine/log_cluster.py",
      "jarvis_paths": [
        "src/dual_engine/log_cluster.py",
        "sidecar/src/log-cluster.ts",
        "src/tech_ops/log_analysis.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 115th batch A (2026-12-21): log-cluster judgement (input cap/truncation plan, level normalization WARN->WARNING and unknown->INFO, level counts in first-seen order, error count/rate, clustering by signature with per-cluster level counts and first/last timestamp selection, (-count, signature) ordering capped at 50 clusters, total/dropped-cross-space/cluster-total accounting) true-ported to TypeScript sole authority sidecar/src/log-cluster.ts (IPC log.cluster, real Space envelope guard, fail-closed no fallback); Python src/tech_ops/log_analysis.py analyze judgement deleted, adapter only over src/dual_engine/log_cluster.py (parsing/redaction/signature extraction stays Python; only typed facts -- presence, cross-Space comparison outcome, level category code, opaque signature index with sort rank, timestamp truthiness -- cross IPC; log text/signatures/samples/timestamp values/record Space values never cross). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/log-cluster.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tech_ops/log_analysis.py"
      ],
      "wiring_status": "wired default on: log cluster judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no verdict fabricated)",
      "jarvis_path": "src/dual_engine/contract_expiry.py",
      "jarvis_paths": [
        "src/dual_engine/contract_expiry.py",
        "sidecar/src/contract-expiry.ts",
        "src/ai/contract_expiry.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 116th batch A (2026-12-21): contract-expiry judgement (register validation order space/title/date/lead and truncation plan, get/list Space isolation with expiry ordering, due window days_left<=lead_days with days_left ordering, patrol poll due/notify-once-per-expiry decision incl. decided-prefix before a malformed-row error, renew validation order) true-ported to TypeScript sole authority sidecar/src/contract-expiry.ts (IPC contract.expiry, real Space envelope guard for ledger ops and global_legacy for the cross-Space patrol poll, fail-closed no fallback); Python src/ai/contract_expiry.py judgement deleted, adapter only over src/dual_engine/contract_expiry.py (ledger storage/date parsing/notification stays Python; only typed facts -- presence/match booleans, date ordinals, lead integers, row indices/expiry sort ranks -- cross IPC; titles/counterparties/contract ids/Space values/date text never cross). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/contract-expiry.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/contract_expiry.py"
      ],
      "wiring_status": "wired default on: contract expiry judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no verdict fabricated)",
      "jarvis_path": "src/dual_engine/inbox_triage.py",
      "jarvis_paths": [
        "src/dual_engine/inbox_triage.py",
        "sidecar/src/inbox-triage.ts",
        "src/ai/inbox_triage.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 117th batch A (2026-12-21): inbox-triage judgement (rule category weights with title/sender hits outweighing text hits, tie order spam/system/supplier/inquiry, other fallback, reason needle selection, priority, points plan, draft/todo variant and subject truncation plan) true-ported to TypeScript sole authority sidecar/src/inbox-triage.ts (IPC inbox.triage, global_legacy envelope guard, fail-closed no fallback); Python src/ai/inbox_triage.py judgement deleted, adapter only over src/dual_engine/inbox_triage.py (injection inspection/credential scrub/sentence splitting stays Python; only typed facts -- per-needle hit location codes, high-hint hit booleans, instruction-like outcome, sentence count, title presence -- cross IPC; sender/title/text/channel and needle text never cross). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/inbox-triage.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/inbox_triage.py"
      ],
      "wiring_status": "wired default on: inbox triage judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated amount)",
      "jarvis_path": "src/dual_engine/ledger_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/ledger_judgement.py",
        "sidecar/src/ledger-judgement.ts",
        "src/calendar_ledger/ledger.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 118th batch A (2026-12-21): ledger judgement (labeled amount candidates beating bare ones, max candidate selection, Python round-half-even to cents, first date match validity, merchant line selection with 30-char cap plan, category keyword first-hit order with other fallback, monthly summary aggregation in first-appearance order) true-ported to TypeScript sole authority sidecar/src/ledger-judgement.ts (IPC ledger.judgement, global_legacy envelope guard, fail-closed no fallback); Python src/calendar_ledger/ledger.py judgement deleted, adapter only over src/dual_engine/ledger_judgement.py (regex extraction/float conversion/SQLite storage/account filter stays Python; only typed facts -- category hit booleans, amount candidate numbers, date year/month/day numbers, merchant line presence booleans, opaque category codes with amount numbers -- cross IPC; receipt/merchant/category text never cross). Validator judgement form after packages/shared/src/validators/*; JARVIS criteria preserved verbatim (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/ledger-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/calendar_ledger/ledger.py"
      ],
      "wiring_status": "wired default on: ledger judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated document)",
      "jarvis_path": "src/dual_engine/document_limits.py",
      "jarvis_paths": [
        "src/dual_engine/document_limits.py",
        "sidecar/src/document-limits.ts",
        "src/documents/generate.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 119th batch A (2026-12-21): document limits judgement (title empty/200 chars, paragraphs 200/5000, table 500 rows/32 cols/5000-char cells, sheets 1..20, sheet name 31 chars and bad-char set with SheetN default plan and duplicate refusal, per sheet 5000 rows/64 cols/5000-char text cells with number/boolean/null passthrough, slides 100, per-slide title gate, bullets 50/5000, validation-versus-engine ordering) moved to TypeScript sole authority sidecar/src/document-limits.ts (IPC documents.limits, global_legacy envelope); Python judgement deleted, src/documents/generate.py is an adapter extracting typed facts and refilling document text locally; reportlab/openpyxl/python-pptx generation stays Python; core unavailable fails closed, no fabricated document.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/document-limits.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/documents/generate.py"
      ],
      "wiring_status": "wired default on: document limits judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated status)",
      "jarvis_path": "src/dual_engine/mcp_preset.py",
      "jarvis_paths": [
        "src/dual_engine/mcp_preset.py",
        "sidecar/src/mcp-preset.ts",
        "src/mcp_client/presets.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 120th batch A (2026-12-21): MCP preset status judgement (catalog lookup by stripped id first-match, four-state status priority not_added > added_disabled > connected > enabled_undiscovered over first same-name entry, discovered-tool dict/name selection, credential_configured tri-state, command-line part order, install env inclusion) moved to TypeScript sole authority sidecar/src/mcp-preset.ts (IPC mcp.presets, global_legacy envelope); Python judgement deleted, src/mcp_client/presets.py is an adapter extracting typed facts and refilling catalog/tool text locally; store registry/discovery/vault listing stays Python; core unavailable fails closed, no fabricated status.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/mcp-preset.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/mcp_client/presets.py"
      ],
      "wiring_status": "wired default on: MCP preset status judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated status)",
      "jarvis_path": "src/dual_engine/offline_status.py",
      "jarvis_paths": [
        "src/dual_engine/offline_status.py",
        "sidecar/src/offline-status.ts",
        "src/gateway/offline.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 121st batch A (2026-12-21): offline capability status judgement (online/degraded mode, real-backend selection with stub never selected and first available real backend winning, local_model availability, local files/scheduler always available, cloud capabilities only while online) moved to TypeScript sole authority sidecar/src/offline-status.ts (IPC offline.status, global_legacy envelope); Python judgement deleted, src/gateway/offline.py is an adapter extracting typed facts and refilling probe/detail/tier locally; probe/harness IO stays Python; core unavailable fails closed, no fabricated status.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/offline-status.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/offline.py"
      ],
      "wiring_status": "wired default on: offline capability status judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated navigation verdict)",
      "jarvis_path": "src/dual_engine/chat_nav.py",
      "jarvis_paths": [
        "src/dual_engine/chat_nav.py",
        "sidecar/src/chat-nav.ts",
        "src/gateway/chat_nav.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 122nd batch A (2026-12-21): chat navigation judgement (explicit open/show intent gate, first page in catalogue order whose trigger phrases hit wins, Operations precedes Overview so the enterprise overview is never swallowed by the plain overview) moved to TypeScript sole authority sidecar/src/chat-nav.ts (IPC chat.nav, global_legacy envelope); Python judgement deleted, src/gateway/chat_nav.py is an adapter extracting typed facts (has_text/open_hint booleans, per-page phrase-hit booleans) and refilling page_id/hash/title locally; the user's chat text, phrase catalogue and titles never cross IPC; core unavailable fails closed, no fabricated navigation verdict.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/chat-nav.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/chat_nav.py"
      ],
      "wiring_status": "wired default on: chat navigation judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated visibility verdict)",
      "jarvis_path": "src/dual_engine/owner_entries.py",
      "jarvis_paths": [
        "src/dual_engine/owner_entries.py",
        "sidecar/src/owner-entries.ts",
        "src/gateway/owner_entries.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 123rd batch A (2026-12-21): owner entries visibility judgement (internal entries and merged double doors hidden from the owner view in registry order, include_internal returns all, filtered counts) moved to TypeScript sole authority sidecar/src/owner-entries.ts (IPC owner.entries, global_legacy envelope); Python judgement deleted, src/gateway/owner_entries.py is an adapter extracting typed facts (include_internal boolean, per-entry internal/merged booleans) and refilling entry dicts locally by index; entry ids, labels, targets and chat hints never cross IPC; core unavailable fails closed, no fabricated visibility verdict.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/owner-entries.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/owner_entries.py"
      ],
      "wiring_status": "wired default on: owner entries visibility judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated plugin list verdict)",
      "jarvis_path": "src/dual_engine/plugin_list.py",
      "jarvis_paths": [
        "src/dual_engine/plugin_list.py",
        "sidecar/src/plugin-list.ts",
        "src/gateway/plugins.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 124th batch A (2026-12-21): plugin list visibility judgement (activatable/active/builtin entries visible in registry order, historical placeholders hidden, total/active/hidden counts) moved to TypeScript sole authority sidecar/src/plugin-list.ts (IPC plugins.list, global_legacy envelope); Python judgement deleted, src/gateway/plugins.py is an adapter extracting typed facts (per-plugin activatable/active/builtin booleans) and refilling serialized plugin dicts locally by index; plugin ids, names, versions, capabilities and errors never cross IPC; core unavailable fails closed, no fabricated plugin list verdict.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/plugin-list.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/plugins.py"
      ],
      "wiring_status": "wired default on: plugin list visibility judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated meeting link verdict)",
      "jarvis_path": "src/dual_engine/meeting_link.py",
      "jarvis_paths": [
        "src/dual_engine/meeting_link.py",
        "sidecar/src/meeting-link.ts",
        "src/gateway/meetings.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 125th batch A (2026-12-21): meeting link platform judgement (Meet over Teams over Zoom priority regardless of position in the event text, empty platform when no link is found, join-hint variant selection, batch counts) moved to TypeScript sole authority sidecar/src/meeting-link.ts (IPC meetings.link, global_legacy envelope); Python judgement deleted, src/gateway/meetings.py is an adapter extracting typed facts (per-event meet/teams/zoom regex-hit booleans) and refilling the meeting URL locally by chosen platform; location, description and meeting URLs never cross IPC; core unavailable fails closed, no fabricated meeting link verdict.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/meeting-link.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/meetings.py"
      ],
      "wiring_status": "wired default on: meeting link platform judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated project summary)",
      "jarvis_path": "src/dual_engine/project_summary.py",
      "jarvis_paths": [
        "src/dual_engine/project_summary.py",
        "sidecar/src/project-summary.ts",
        "src/gateway/projects.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 126th batch A (2026-12-21): project summary judgement (goal task counts with completed_unattributed counted completed, artifact filtering, output dedupe in first-appearance order with artifact-owner over goal-owner over default choice, last-activity max with Python float() coercion, 20-output preview truncation, list sort by last activity descending stable) moved to TypeScript sole authority sidecar/src/project-summary.ts (IPC projects.summary, global_legacy envelope); Python judgement deleted, src/gateway/projects.py is an adapter extracting typed facts (task status strings, artifact shape/dedupe-key/owner-presence facts, stamp facts) and refilling names, titles, paths and owners locally by index/choice; project names, goal titles, artifact paths and account ids never cross IPC; core unavailable fails closed, no fabricated project summary.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/project-summary.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/projects.py"
      ],
      "wiring_status": "wired default on: project summary judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated connection verdict)",
      "jarvis_path": "src/dual_engine/connect_apps_summary.py",
      "jarvis_paths": [
        "src/dual_engine/connect_apps_summary.py",
        "sidecar/src/connect-apps-summary.ts",
        "src/integrations/connect_apps.py",
        "src/gateway/connect_apps.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 127th batch A (2026-12-21): connect-apps summary judgement (nine-status zero-filled counts with unknown statuses appended in first-seen order, total accounts, needs-attention subset, exception-centre attention/open-incident selection, Activepieces revoked-filtered connected-over-probe status with latest-updated fallback incl. Python max tie/NaN semantics, status labels, verified/can-connect, statuses/labels/tool policy catalogue) moved to TypeScript sole authority sidecar/src/connect-apps-summary.ts (IPC connectapps.summary, global_legacy envelope); Python judgement deleted, src/integrations/connect_apps.py and src/gateway/connect_apps.py are adapters extracting typed facts (status strings, incident status + visibility booleans, updated_at numeric facts, probe boolean) and refilling account/incident rows locally by index; account ids, labels, owners, Space ids, credential references and incident bodies never cross IPC; credential/authorization judgement stays Python; core unavailable fails closed, no fabricated connection verdict.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/connect-apps-summary.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/integrations/connect_apps.py",
        "src/gateway/connect_apps.py"
      ],
      "wiring_status": "wired default on: connect-apps summary judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated quality verdict)",
      "jarvis_path": "src/dual_engine/employee_quality.py",
      "jarvis_paths": [
        "src/dual_engine/employee_quality.py",
        "sidecar/src/employee-quality.ts",
        "src/gateway/employees_ext.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 128th batch A (2026-12-21): employee quality judgement (status counts in first-seen order, terminal/in-progress split, completion/failure rates, average completed duration with missing-timestamp count, attempt total, last-task selection, manual retry/takeover rework counts, availability and note selection, incl. Python max/NaN/falsy-stamp and conversion-error replay semantics) moved to TypeScript sole authority sidecar/src/employee-quality.ts (IPC employees.quality, global_legacy envelope); Python judgement deleted, src/gateway/employees_ext.py is an adapter extracting typed facts (status strings, numeric conversion-outcome facts, takeover parse/match booleans, retry count) and refilling employee name and last-task timestamp text locally; employee names, task ids and detail_json bodies never cross IPC; ledger-missing/query-failed fail-soft empty face stays Python; core unavailable fails closed, no fabricated quality verdict.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/employee-quality.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/employees_ext.py"
      ],
      "wiring_status": "wired default on: employee quality judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated team summary verdict)",
      "jarvis_path": "src/dual_engine/team_summary.py",
      "jarvis_paths": [
        "src/dual_engine/team_summary.py",
        "sidecar/src/team-summary.ts",
        "src/ai/team_store.py",
        "src/ai/team_service.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 129th batch A (2026-12-21): team summary judgement (member failed/running/escalated buckets and counts; task completed/failed/blocked/pending buckets, summary line selection order with error-fallback selection, entry fallback selection, incl. Python phase-major comprehension and error-replay semantics) moved to TypeScript sole authority sidecar/src/team-summary.ts (IPC team.summary, global_legacy envelope); Python judgement deleted, src/ai/team_store.py and src/ai/team_service.py are adapters extracting typed facts (per-phase status comparison outcomes, access/format/truthiness error-outcome facts, presence booleans) and refilling roles, titles, errors, results and ids locally by index; none of that text crosses IPC; core unavailable fails closed, no fabricated team summary verdict.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/team-summary.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/team_store.py",
        "src/ai/team_service.py"
      ],
      "wiring_status": "wired default on: team summary judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated upstream error verdict)",
      "jarvis_path": "src/dual_engine/upstream_error.py",
      "jarvis_paths": [
        "src/dual_engine/upstream_error.py",
        "sidecar/src/upstream-error.ts",
        "src/ai/providers.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 130th batch A (2026-12-21): upstream error classification judgement (existing sanitised label first; context/quota keyword hits before status; 402/407/3xx/5xx/400/401/403/404/429 branches; no-status or fake-200 HTML-first keyword ladder, incl. Python comparison error-replay semantics) moved to TypeScript sole authority sidecar/src/upstream-error.ts (IPC upstream.error, global_legacy envelope); Python judgement deleted, src/ai/providers.py is an adapter extracting typed facts (existing-label presence boolean, per-token-group hit booleans, per-comparison outcome/error facts) and refilling the existing label locally; upstream error text and exception messages never cross IPC; core unavailable fails closed, no fabricated upstream error verdict.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/upstream-error.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/providers.py"
      ],
      "wiring_status": "wired default on: upstream error classification judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated file group verdict)",
      "jarvis_path": "src/dual_engine/file_classify.py",
      "jarvis_paths": [
        "src/dual_engine/file_classify.py",
        "sidecar/src/file-classify.ts",
        "src/gateway/a2b.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 131st batch A (2026-12-21): file classification judgement (invoice keyword group first, then contract keyword group, then extension groups image/sheet/document/audio/video/archive in catalogue order, else other, reason strings naming the group first keyword/extension, incl. lowered-name conversion error-replay semantics) moved to TypeScript sole authority sidecar/src/file-classify.ts (IPC file.classify, global_legacy envelope); Python judgement deleted, src/gateway/a2b.py is an adapter extracting typed facts (per-keyword-group hit booleans, per-extension-group hit booleans, lowered-name error outcome); file name and path hint never cross IPC; core unavailable fails closed, no fabricated file group verdict.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/file-classify.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/a2b.py"
      ],
      "wiring_status": "wired default on: file classification judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated failure label)",
      "jarvis_path": "src/dual_engine/model_failure.py",
      "jarvis_paths": [
        "src/dual_engine/model_failure.py",
        "sidecar/src/model-failure-judgement.ts",
        "src/ai/llm_support.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 132nd batch A (2026-12-21): model failure description judgement (quota first, then invalid key, then timeout, then rate limit, then not configured, else unknown, with label and next-step advice; retry advice transient vs fix-configuration-first, incl. text-conversion error-replay semantics) moved to TypeScript sole authority sidecar/src/model-failure-judgement.ts (IPC model.failure, global_legacy envelope); Python judgement deleted, src/ai/llm_support.py is an adapter extracting typed facts (per-class hit booleans, transient hit boolean, text-conversion error outcome); error text never crosses IPC; core unavailable fails closed, no fabricated failure label.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/model-failure-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/llm_support.py"
      ],
      "wiring_status": "wired default on: file classification judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated difficulty level)",
      "jarvis_path": "src/dual_engine/difficulty.py",
      "jarvis_paths": [
        "src/dual_engine/difficulty.py",
        "sidecar/src/difficulty-judgement.ts",
        "src/ai/reasoned_reply.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 133rd batch A (2026-12-21): difficulty judgement (explicit deep-thinking request, or >=2 distinct reasoning keywords, or >=400 chars with >=1 reasoning keyword, else daily, with verbatim reasons, incl. text-conversion error-replay semantics) moved to TypeScript sole authority sidecar/src/difficulty-judgement.ts (IPC difficulty.classify, global_legacy envelope); Python judgement deleted, src/ai/reasoned_reply.py is an adapter extracting typed facts (matched catalogue words, text length, text-conversion error outcome); question text never crosses IPC; core unavailable fails closed, no fabricated difficulty level.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/difficulty-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/reasoned_reply.py"
      ],
      "wiring_status": "wired default on: difficulty judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated observation verdict)",
      "jarvis_path": "src/dual_engine/perception.py",
      "jarvis_paths": [
        "src/dual_engine/perception.py",
        "sidecar/src/perception-judgement.ts",
        "src/ai/perception.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 134th batch A (2026-12-21): perception judgement (text entity first-hit keyword and empty/understood state, OCR entity/state and mean line confidence, audio entity/state/confidence, video frame-text dedupe first-occurrence with first-seen timeline order incl. NaN frame-time sort order, multi-source combine part selection with understood/total counts and overall state, modality availability derivation with ready count, perceiver kind selection, stub verdict, video frame clamp with int-conversion error replay) moved to TypeScript sole authority sidecar/src/perception-judgement.ts (IPC perception.judgement, global_legacy envelope); Python judgement deleted, src/ai/perception.py is an adapter extracting typed facts (word counts, keyword hit counts, text presence, line confidence values, frame times with opaque text-group indices, state/modality equality probes, engine availability booleans); raw content/keywords/engine names/file names never cross IPC; core unavailable fails closed, no fabricated observation verdict.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/perception-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/perception.py"
      ],
      "wiring_status": "wired default on: perception judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated rebuttal verdict)",
      "jarvis_path": "src/dual_engine/rebuttal.py",
      "jarvis_paths": [
        "src/dual_engine/rebuttal.py",
        "sidecar/src/rebuttal-judgement.ts",
        "src/ai/reasoned_reply.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 135th batch A (2026-12-21): rebuttal judgement (risk flags delete-important/overspend first money match/known-wrong-path, structured fact conflict numeric-disjoint before negation with first matching fact, rebuttal triggering fact-conflict priority over risk, presentation section selection, group discussion sourced-side wins vs unresolved, incl. conversion error replay order) moved to TypeScript sole authority sidecar/src/rebuttal-judgement.ts (IPC rebuttal.judgement, global_legacy envelope); Python judgement deleted, src/ai/reasoned_reply.py is an adapter extracting typed facts (regex hit booleans, money amounts with unit class, budget value, digit sequences, per-entry hit/presence booleans, opaque subject/value group indices, conversion error outcomes); user text/fact subjects-values-sources/wrong-path patterns/bot names never cross IPC; core unavailable fails closed, no fabricated rebuttal verdict.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/rebuttal-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/reasoned_reply.py"
      ],
      "wiring_status": "wired default on: rebuttal judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated config verdict)",
      "jarvis_path": "src/dual_engine/routine_config.py",
      "jarvis_paths": [
        "src/dual_engine/routine_config.py",
        "sidecar/src/routine-config-judgement.ts",
        "src/tasks/routines.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 136th batch A (2026-12-21): routine config validation (execution window shape/range, cost limit none/bool/numeric/bounds, cost period selection, email/calendar trigger keyword presence/mode/minutes bounds, plan step per-item checks in deleted Python order, E6 condition selection, incl. conversion error replay) moved to TypeScript sole authority sidecar/src/routine-config-judgement.ts (IPC routine.config, global_legacy envelope); Python judgement deleted, src/tasks/routines.py is an adapter extracting typed facts (segment counts, integer conversion outcomes, numeric values with conversion error kinds, enum equality probes, field presence booleans, entry structure probes); keyword/title/step/chain text never cross IPC; core unavailable fails closed, no fabricated config verdict.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/routine-config-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/routines.py"
      ],
      "wiring_status": "wired default on: routine config validation"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated layout verdict)",
      "jarvis_path": "src/dual_engine/office_layout.py",
      "jarvis_paths": [
        "src/dual_engine/office_layout.py",
        "sidecar/src/office-layout-judgement.ts",
        "src/company_space/store.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 137th batch A (2026-12-21): office layout judgement (design-field whitelist, nested business-key refusal in traversal order, unknown top-level keys, theme_color shape, scale conversion and 0.7-1.4 bounds, serialized size cap, office template name validation, incl. conversion error replay) moved to TypeScript sole authority sidecar/src/office-layout-judgement.ts (IPC office.layout, global_legacy envelope); Python judgement deleted, src/company_space/store.py is an adapter extracting typed facts (nested-key forbidden probes, top-key known probes with unknown sort order, theme regex probe, scale numeric value, serialized length, template probe, conversion error outcomes); layout key names and values never cross IPC; core unavailable fails closed, no fabricated layout verdict.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/office-layout-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/company_space/store.py"
      ],
      "wiring_status": "wired default on: office layout judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated registry verdict)",
      "jarvis_path": "src/dual_engine/registry_fields.py",
      "jarvis_paths": [
        "src/dual_engine/registry_fields.py",
        "sidecar/src/registry-field-judgement.ts",
        "src/workbench/store.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 138th batch A (2026-12-21): registry field judgement (mascot avatar_id whitelist with chief-only jarvis-family-00 gate, memory_scope whitelist with private default, incl. str-coercion and probe error-replay semantics) moved to TypeScript sole authority sidecar/src/registry-field-judgement.ts (IPC registry.fields, global_legacy envelope); Python judgement deleted, src/workbench/store.py is an adapter extracting typed facts (empty/custom/mascot/chief and empty/known-scope equality probes, allow_chief boolean, conversion/probe error steps); field values never cross IPC; core unavailable fails closed, no fabricated registry verdict.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/registry-field-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/workbench/store.py"
      ],
      "wiring_status": "wired default on: registry field judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated scenario verdict)",
      "jarvis_path": "src/dual_engine/scenario_validation.py",
      "jarvis_paths": [
        "src/dual_engine/scenario_validation.py",
        "sidecar/src/scenario-validation-judgement.ts",
        "src/common/scenario_sim.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 139th batch A (2026-12-21): scenario validation judgement (trials/seed/deadline header checks, options shape, option name/numeric fields with defect-rate/quantity bounds in deleted Python order, empty options, duplicate names, incl. conversion error-replay semantics) moved to TypeScript sole authority sidecar/src/scenario-validation-judgement.ts (IPC scenario.validation, global_legacy envelope); Python judgement deleted, src/common/scenario_sim.py is an adapter extracting typed step facts; option names and numeric values never cross IPC; core unavailable fails closed, no fabricated scenario verdict, no simulation.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/scenario-validation-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/scenario_sim.py"
      ],
      "wiring_status": "wired default on: scenario validation judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated snapshot verdict, no rollback)",
      "jarvis_path": "src/dual_engine/org_snapshot.py",
      "jarvis_paths": [
        "src/dual_engine/org_snapshot.py",
        "sidecar/src/org-snapshot-judgement.ts",
        "src/gateway/org.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 140th batch A (2026-12-21): org snapshot rollback validation judgement (snapshot structure, node id presence/duplicates, kind set, name presence, numeric conversion outcome, parent existence, hierarchy cycles, assignment id presence/duplicates, node reference, subject type set, subject presence, reports-to reference, in deleted Python order, incl. conversion error-replay semantics) moved to TypeScript sole authority sidecar/src/org-snapshot-judgement.ts (IPC org.snapshot, global_legacy envelope); Python judgement deleted, src/gateway/org.py is an adapter extracting typed facts and id equality tokens; node names/descriptions, assignment labels/titles and subject ids never cross IPC; core unavailable fails closed, no fabricated snapshot verdict, no rollback.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/org-snapshot-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/org.py"
      ],
      "wiring_status": "wired default on: org snapshot judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated report, nothing stored)",
      "jarvis_path": "src/dual_engine/seo_structure.py",
      "jarvis_paths": [
        "src/dual_engine/seo_structure.py",
        "sidecar/src/seo-structure-judgement.ts",
        "src/ai/seo_check.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 141st batch A (2026-12-21): SEO structure judgement (Space/body presence, title/meta length bands, heading bands, word-count band, keyword density and position, Flesch/average-sentence readability, issue order and score, in deleted Python order, incl. conversion error-replay semantics and Python round-half-even) moved to TypeScript sole authority sidecar/src/seo-structure-judgement.ts (IPC seo.structure, global_legacy envelope); Python judgement deleted, src/ai/seo_check.py is an adapter extracting typed count facts and a syllable histogram; title/body/meta/keyword text never cross IPC; core unavailable fails closed, no fabricated report, nothing stored.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/seo-structure-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/seo_check.py"
      ],
      "wiring_status": "wired default on: seo structure judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated template verdict, nothing stored)",
      "jarvis_path": "src/dual_engine/org_template.py",
      "jarvis_paths": [
        "src/dual_engine/org_template.py",
        "sidecar/src/org-template-judgement.ts",
        "src/gateway/org_templates.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 142nd batch A (2026-12-21): org template validation judgement (payload kind/schema version, template name/root presence, recursive node depth, node key shape and duplicates, node name cleaning, sibling casefold duplicates, node kind set, description cleaning, children shape, node-count cap, industry/description/version/sort tail, in deleted Python order, incl. conversion error-replay semantics) moved to TypeScript sole authority sidecar/src/org-template-judgement.ts (IPC org.template, global_legacy envelope); Python judgement deleted, src/gateway/org_templates.py is an adapter extracting typed facts and equality tokens; template/node names, descriptions and industry text never cross IPC; core unavailable fails closed, no fabricated template verdict, nothing stored.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/org-template-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/org_templates.py"
      ],
      "wiring_status": "wired default on: org template judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated dependency verdict, nothing installed or stored)",
      "jarvis_path": "src/dual_engine/skill_dependency.py",
      "jarvis_paths": [
        "src/dual_engine/skill_dependency.py",
        "sidecar/src/skill-dependency-judgement.ts",
        "src/gateway/skill_import.py",
        "src/gateway/skill_packages.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 143rd batch A (2026-12-21): skill dependency judgement (declaration shape, separator refusal, bare-version convergence, constraint validity, missing name, casefold de-duplication after constraint validation, the 20-declaration cap after the whole list, dependency status missing/satisfied/version_unmet with note kind, uninstall-guard dependent match, in deleted Python order, incl. conversion error-replay semantics) moved to TypeScript sole authority sidecar/src/skill-dependency-judgement.ts (IPC skill.dependency, global_legacy envelope); Python judgement deleted, src/gateway/skill_import.py and src/gateway/skill_packages.py are adapters extracting typed facts and equality tokens; skill names, constraint and version text never cross IPC; core unavailable fails closed, no fabricated dependency verdict, nothing installed or stored.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/skill-dependency-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/skill_import.py",
        "src/gateway/skill_packages.py"
      ],
      "wiring_status": "wired default on: skill dependency judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated record verdict, nothing stored)",
      "jarvis_path": "src/dual_engine/skill_record.py",
      "jarvis_paths": [
        "src/dual_engine/skill_record.py",
        "sidecar/src/skill-record-judgement.ts",
        "src/gateway/skill_store.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 144th batch A (2026-12-21): skill record judgement (name/description length gates, capability and string-list de-duplication with the 50-capability cap, storage dependency convergence, allowed source set, same-name conflict scan, find-by-name match, create/package-field shaping, in deleted Python order, incl. conversion error-replay semantics) moved to TypeScript sole authority sidecar/src/skill-record-judgement.ts (IPC skill.record, global_legacy envelope); Python judgement deleted, src/gateway/skill_store.py is an adapter extracting typed facts and equality tokens; skill names, descriptions and all other text never cross IPC; core unavailable fails closed, no fabricated record verdict, nothing stored.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/skill-record-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/skill_store.py"
      ],
      "wiring_status": "wired default on: skill record judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated retrospective, wrappers report failed)",
      "jarvis_path": "src/dual_engine/skill_draft_review.py",
      "jarvis_paths": [
        "src/dual_engine/skill_draft_review.py",
        "sidecar/src/skill-draft-review-judgement.ts",
        "src/gateway/skill_draft_review.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 145th batch A (2026-12-21): skill draft review judgement (reviewable terminal gates, done/failed partition, outcome derivation, evidence selection and de-duplication, 400-char evidence clip cap, id de-duplication with first-20 slice, employee attribution and step evidence key priority, in deleted Python order, incl. conversion error-replay semantics) moved to TypeScript sole authority sidecar/src/skill-draft-review-judgement.ts (IPC skill.draft_review, global_legacy envelope); Python judgement deleted, src/gateway/skill_draft_review.py is an adapter extracting typed facts and equality tokens; titles, evidence, errors, names and ids never cross IPC; core unavailable fails closed, no fabricated retrospective, wrappers report failed.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/skill-draft-review-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/skill_draft_review.py"
      ],
      "wiring_status": "wired default on: skill draft review judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated chunks, nothing ingested)",
      "jarvis_path": "src/dual_engine/knowledge_chunk.py",
      "jarvis_paths": [
        "src/dual_engine/knowledge_chunk.py",
        "sidecar/src/knowledge-chunk-judgement.ts",
        "src/knowledge/chunker.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 146th batch A (2026-12-21): knowledge chunk judgement (fixed-window offsets with overlap normalisation, sentence-boundary grouping, heading hierarchy stack, paragraph/table/code block division, grouping size cap, overlong hard cut, short parent-body merge, cross-page sentence stitching, in deleted Python order, incl. conversion error-replay semantics) moved to TypeScript sole authority sidecar/src/knowledge-chunk-judgement.ts (IPC knowledge.chunk, global_legacy envelope); Python judgement deleted, src/knowledge/chunker.py is an adapter extracting typed facts (lengths, line-prefix probes, heading character-class strings, equality tokens, suffix character classes), document text and heading titles never cross IPC, chunk bodies and titles refilled locally; validator judgement form, no verbatim copy",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/skill-draft-review-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/knowledge/chunker.py"
      ],
      "wiring_status": "wired default on: knowledge chunk judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated manifest verdict, upgrade refused)",
      "jarvis_path": "src/dual_engine/upgrade_file_manifest.py",
      "jarvis_paths": [
        "src/dual_engine/upgrade_file_manifest.py",
        "sidecar/src/upgrade-file-manifest-judgement.ts",
        "src/upgrade/filemanifest.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 147th batch A (2026-12-21): upgrade file manifest judgement (entry shape, path presence, safe-relpath outcome, sha256 hex shape, size validity, empty/duplicate manifest, missing/extra/size/hash problems in deleted Python order with short-list and problem truncation, checked-bytes summary, incl. conversion error-replay semantics) moved to TypeScript sole authority sidecar/src/upgrade-file-manifest-judgement.ts (IPC upgrade.file_manifest, global_legacy envelope); Python judgement deleted, src/upgrade/filemanifest.py is an adapter extracting typed facts (entry shape, path state, equality tokens, sort ranks, sha regex probe, size type/value, conversion-error outcomes), paths and sha values never cross IPC, messages refilled locally; safe_relpath stays in src/upgrade/archive.py, manifest digest / zip reading stay Python data plane; validator judgement form, no verbatim copy",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/upgrade-file-manifest-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/upgrade/filemanifest.py"
      ],
      "wiring_status": "wired default on: upgrade file manifest judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated structure verdict)",
      "jarvis_path": "src/dual_engine/markdown_structure.py",
      "jarvis_paths": [
        "src/dual_engine/markdown_structure.py",
        "sidecar/src/markdown-structure-judgement.ts",
        "src/common/markdown_structure.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 148th batch A (2026-12-21): markdown structure judgement (top-level heading/paragraph selection, empty-heading skip and category reset, image-only paragraph rejection, inline de-marking assembly, bullet-item collection with ordered/blockquote exclusion and nested flattening, first-paragraph body, empty-item filtering) moved to TypeScript sole authority sidecar/src/markdown-structure-judgement.ts (IPC markdown.structure, global_legacy envelope); Python judgement deleted, src/common/markdown_structure.py is an adapter extracting typed facts (token type/level, inline child kind tree, opaque word-piece indices, whitespace/strip booleans), original text never crosses IPC, words refilled locally; markdown-it-py parsing and word-piece extraction stay Python data plane; validator judgement form, no verbatim copy",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/markdown-structure-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/markdown_structure.py"
      ],
      "wiring_status": "wired default on: markdown structure judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated research verdict)",
      "jarvis_path": "src/dual_engine/deep_research.py",
      "jarvis_paths": [
        "src/dual_engine/deep_research.py",
        "sidecar/src/deep-research-judgement.ts",
        "src/ai/deep_research.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 150th batch A (2026-12-21): deep research judgement (sub-question selection, round/result clamps, follow-up term ranking and first-not-contained selection behind the round-2 gate, source collect dedupe/count, deep-read limit clamp, finalize aggregation) moved to TypeScript sole authority sidecar/src/deep-research-judgement.ts (IPC research.deep, global_legacy envelope); Python judgement deleted, src/ai/deep_research.py is an adapter extracting typed facts (equality codes, lengths, lexicographic ranks, stopword/digit/contained probes, conversion outcomes, counts), question/titles/terms/URLs never cross IPC; regex splitting/word extraction, search/read IO, source normalisation and Markdown assembly stay Python data plane; validator judgement form, no verbatim copy",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/deep-research-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/deep_research.py"
      ],
      "wiring_status": "wired default on: deep research judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated cost verdict)",
      "jarvis_path": "src/dual_engine/cost_cli.py",
      "jarvis_paths": [
        "src/dual_engine/cost_cli.py",
        "sidecar/src/cost-cli-judgement.ts",
        "src/cli/cost_commands.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 151st batch A (2026-12-21): cost CLI judgement (overview / breakdown / daily / period aggregation, budget remaining / pct_used and existence verdicts, alert flattening, forecast daily-total ordering and projected rounding aggregation, Python round-half-even semantics) moved to TypeScript sole authority sidecar/src/cost-cli-judgement.ts (IPC cost.cli, global_legacy envelope); Python judgement deleted, src/cli/cost_commands.py is an adapter extracting typed facts (amount kind + decimal string, equality codes, lexicographic ranks, strptime/ISO probes, truthiness/hashability probes, index outcomes), dates/category/budget names never cross IPC; argparse registration/dispatch, demo seed data, Budget dataclass/in-memory storage and forecast_series least-squares stay Python data plane; validator judgement form, no verbatim copy",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/cost-cli-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/cli/cost_commands.py"
      ],
      "wiring_status": "wired default on: cost CLI judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated solution verdict)",
      "jarvis_path": "src/dual_engine/solution_cli.py",
      "jarvis_paths": [
        "src/dual_engine/solution_cli.py",
        "sidecar/src/solution-cli-judgement.ts",
        "src/cli/solution_commands.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 153rd batch A (2026-12-21): solution CLI judgement (template list category/search filtering, name.lower() ordering and offset/limit slice pagination, info/deploy/status/configure/metrics existence gates, deploy config truthiness selection, status uptime max(0.0, round(x, 2)) with Python semantics, metrics key selection order) moved to TypeScript sole authority sidecar/src/solution-cli-judgement.ts (IPC solution.cli, global_legacy envelope); Python judgement deleted, src/cli/solution_commands.py is an adapter extracting typed facts (truthiness/equality/containment/lookup probe outcomes, lowered-name lexicographic ranks, slice index probes, uptime numeric facts), template names/descriptions/tags/config/metrics values never cross IPC; argparse registration/dispatch, demo seed data, SolutionTemplate/SolutionDeployment dataclass/in-memory storage, uuid/timestamp generation and config.update mutation stay Python data plane; validator judgement form, no verbatim copy",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/solution-cli-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/cli/solution_commands.py"
      ],
      "wiring_status": "wired default on: solution CLI judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated reminder verdict)",
      "jarvis_path": "src/dual_engine/reminders_cli.py",
      "jarvis_paths": [
        "src/dual_engine/reminders_cli.py",
        "sidecar/src/reminders-cli-judgement.ts",
        "src/tasks/reminders_cli.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 154th batch A (2026-12-21): reminders CLI judgement (list collection ordering sort-then-reverse, status labels with missed-vs-completed delivery-count distinction, repeat labels, active gate, counts aggregate, failures failed+unknown merge ordering by delivery id descending with limit slice and status/title-source labels, dead-letter job/user filtering, title fallback and ordering by dead-lettered time descending with limit slice, history ordering by id descending with limit slice and status/ack labels, --limit positive-int gate) moved to TypeScript sole authority sidecar/src/reminders-cli-judgement.ts (IPC reminders.cli, global_legacy envelope); Python judgement deleted, src/tasks/reminders_cli.py is an adapter extracting typed facts (equality/truthiness/lookup probe outcomes, sort-key ranks and numeric facts, int conversion outcomes, limit index probes), reminder titles/user ids/error text never cross IPC; argparse registration/dispatch, SQLite store queries, local timezone formatting and text/JSON rendering stay Python data plane; validator judgement form, no verbatim copy",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/reminders-cli-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/reminders_cli.py"
      ],
      "wiring_status": "wired default on: reminders CLI judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated plan verdict)",
      "jarvis_path": "src/dual_engine/plan_steps.py",
      "jarvis_paths": [
        "src/dual_engine/plan_steps.py",
        "sidecar/src/plan-steps-judgement.ts",
        "src/gateway/plans.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 155th batch A (2026-12-21): plan steps validation judgement (empty/over-50 steps gate, per-step dict shape, title/what non-empty, assignee five-role set, risk three-tier set, targets string-list gate, output reversible/approval_required truth judgement) moved to TypeScript sole authority sidecar/src/plan-steps-judgement.ts (IPC plan.steps, global_legacy envelope); Python judgement deleted, src/gateway/plans.py _validate_steps is an adapter extracting typed facts (shape/truthiness/equality probe outcomes, conversion error kinds), step title/what/targets/bot_id text never cross IPC; FastAPI request models, plan storage and approval state machine, bot identity resolution and event/audit emission stay Python data plane; validator judgement form, no verbatim copy",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/plan-steps-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/plans.py"
      ],
      "wiring_status": "wired default on: plan steps validation judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated ingest verdict)",
      "jarvis_path": "src/dual_engine/radar_ingest.py",
      "jarvis_paths": [
        "src/dual_engine/radar_ingest.py",
        "sidecar/src/radar-ingest-judgement.ts",
        "src/ai/opportunity_radar.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 156th batch A (2026-12-21): radar ingest validation judgement (space non-empty, kind five-class set, label non-empty, favorable up/down set, series empty/over-500/sample-valid gates, schedule empty/over-200/interval dict shape, interval time-parse and end-after-start gates, file path non-empty) moved to TypeScript sole authority sidecar/src/radar-ingest-judgement.ts (IPC radar.ingest, own-space envelope, empty space under global_legacy); Python judgement deleted, src/ai/opportunity_radar.py ingest_signal/_validate_interval/_require_space is an adapter extracting typed facts (conversion/equality probe outcomes, lengths, sample and time-parse outcomes, interval comparison probe), space/label/kind/file_path and interval label text never cross IPC; ledger storage, uuid/timestamps, file fingerprinting, zscore/ISO-parse mature delegations and finding/notification/audit emission stay Python data plane; validator judgement form, no verbatim copy",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/radar-ingest-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/opportunity_radar.py"
      ],
      "wiring_status": "wired default on: radar ingest validation judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated org verdict)",
      "jarvis_path": "src/dual_engine/org_cli.py",
      "jarvis_paths": [
        "src/dual_engine/org_cli.py",
        "sidecar/src/org-cli-judgement.ts",
        "src/cli/org_commands.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 152nd batch A (2026-12-21): org CLI judgement (org tree root/child selection and recursion order with manager presence and member counts, team/member name ordering, member team/role/agent filtering, add/remove member gates, role hierarchy counts, capacity filtering/summation/averaging with Python round-half-even semantics, performance scope selection) moved to TypeScript sole authority sidecar/src/org-cli-judgement.ts (IPC org.cli, global_legacy envelope); Python judgement deleted, src/cli/org_commands.py is an adapter extracting typed facts (id equality codes, name lexicographic ranks, role equality probes, truthiness/lookup/length probe outcomes, capacity numeric facts), team/member names/emails/descriptions never cross IPC; argparse registration/dispatch, demo seed data, Team/Member dataclass/in-memory storage stay Python data plane; validator judgement form, no verbatim copy",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/org-cli-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/cli/org_commands.py"
      ],
      "wiring_status": "wired default on: org CLI judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated patrol verdict)",
      "jarvis_path": "src/dual_engine/content_patrol.py",
      "jarvis_paths": [
        "src/dual_engine/content_patrol.py",
        "sidecar/src/content-patrol-judgement.ts",
        "src/tasks/content_patrol.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 149th batch A (2026-12-21): content patrol judgement (entry completion, duplicate/over-planned/overdue/stalled/declared-total anomaly judgement in written order, progress/group aggregation) moved to TypeScript sole authority sidecar/src/content-patrol-judgement.ts (IPC content.patrol, global_legacy envelope); Python judgement deleted, src/tasks/content_patrol.py is an adapter extracting typed facts (planned/done/declared/threshold numbers, done-marker hit boolean, opaque item/group indices with sort ranks, due/activity day offsets), item ids/titles/group names/status text never cross IPC; ledger parsing, marker extraction, date arithmetic and message assembly stay Python data plane; validator judgement form, no verbatim copy",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/content-patrol-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/content_patrol.py"
      ],
      "wiring_status": "wired default on: content patrol judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated score verdict)",
      "jarvis_path": "src/dual_engine/llm_eval_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/llm_eval_judgement.py",
        "sidecar/src/llm-evaluation-judgement.ts",
        "src/evaluation/llm_eval.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 157th batch A (2026-12-21): LLM eval validation judgement (metric five-class whitelist, output string gate, reference required for equals/contains/levenshtein, opik import gate before the regex-pattern gate, score failure wrap, finite-value gate, result name fallback, record space non-empty, dataset/model/actor 128-char record-field cuts) moved to TypeScript sole authority sidecar/src/llm-evaluation-judgement.ts (IPC evaluation.llm_eval, record own-space envelope, empty space and bare score under global_legacy); Python judgement deleted, src/evaluation/llm_eval.py score_local/_metric_instance/record_score is an adapter extracting typed facts (conversion/equality probe outcomes, type flags, import outcome, finite probes, lengths), metric/output/reference/regex/result and record-field text never cross IPC; Opik heuristic metric computation (mature delegation), ledger storage, timestamps and eval summary Space-scoped SQL read stay Python data plane; validator judgement form, no verbatim copy",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/llm-evaluation-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/evaluation/llm_eval.py"
      ],
      "wiring_status": "wired default on: llm eval validation judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated graph verdict)",
      "jarvis_path": "src/dual_engine/code_graph_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/code_graph_judgement.py",
        "sidecar/src/code-graph-judgement.ts",
        "src/ai/code_graph.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 158th batch A (2026-12-21): code graph judgement (space non-empty gate, status built/available/count inclusion, not-built load gate, concept non-empty gate, node dedupe by id last-at-first-position, label/id substring match selection, link source/target selection, callers calls-relation + target filter, build preflight root-executable-space order and success/fallback/failure outcome) moved to TypeScript sole authority sidecar/src/code-graph-judgement.ts (IPC code.graph, own-space envelope, empty space under global_legacy); Python judgement deleted, src/ai/code_graph.py status/explain/callers/build is an adapter extracting typed facts (truthiness/conversion/lookup/hash/contains/membership/relation equality probe outcomes, id equality codes, counts, file-existence and process outcome facts), concept/node label-id/link/root/path text never cross IPC; Graphify CLI build (mature delegation) and subprocess, graph.json read and JSON parse, Space directory hash, meta persistence and fallback move stay Python data plane; validator judgement form, no verbatim copy",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/code-graph-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/code_graph.py"
      ],
      "wiring_status": "wired default on: code graph judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated briefing verdict)",
      "jarvis_path": "src/dual_engine/morning_briefing_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/morning_briefing_judgement.py",
        "sidecar/src/morning-briefing-judgement.ts",
        "src/tasks/briefing.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 159th batch A (2026-12-22): morning briefing judgement (yesterday routine success/failed counts with failed top-5 selection, due-today routine selection and ordering, today reminder daily/weekly/once selection and ordering, calendar section presence, pending-approval count/title-suffix presence, per-source degraded section order with empty-day fallback, routine-template matching/state/enable-disable outcome) moved to TypeScript sole authority sidecar/src/morning-briefing-judgement.ts (IPC briefing.morning, global_legacy envelope); Python judgement deleted, src/tasks/briefing.py build_morning_briefing/list_template_states/set_template_enabled is an adapter extracting typed facts (truthiness/equality probe outcomes, counts, day-window membership probe outcomes, sort-key ranks, source-error markers), owner/routine name/reminder title/calendar title/approval title/error text never cross IPC; store reads, timezone/day-bound conversion and date parsing, text rendering and routine create/update persistence stay Python data plane; validator judgement form, no verbatim copy",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/morning-briefing-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/briefing.py"
      ],
      "wiring_status": "wired default on: morning briefing judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated brief verdict)",
      "jarvis_path": "src/dual_engine/daily_brief_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/daily_brief_judgement.py",
        "sidecar/src/daily-brief-judgement.ts",
        "src/tasks/morning_brief.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 160th batch A (2026-12-22): daily brief judgement (email not-connected gate with unread top-5 selection and overflow count, calendar empty-day verdict, hot-topics disabled gate with no-sources degradation and top-5 selection, todos digest title-line stripping with digest/reminder dual-source error precedence and empty-todos fallback, fixed four-section assembly order) moved to TypeScript sole authority sidecar/src/daily-brief-judgement.ts (IPC brief.daily, global_legacy envelope); Python judgement deleted, src/tasks/morning_brief.py build_daily_brief is an adapter extracting typed facts (truthiness/error probe outcomes, counts, title-line probe, line indices), owner/sender/subject/snippet/calendar title/hot title/digest and reminder text/error text never cross IPC; source reads, timezone/day-bound conversion, text rendering, archive/run-record persistence and chat delivery stay Python data plane; validator judgement form, no verbatim copy",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/daily-brief-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/morning_brief.py"
      ],
      "wiring_status": "wired default on: daily brief judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated drill verdict)",
      "jarvis_path": "src/dual_engine/chaos_drill_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/chaos_drill_judgement.py",
        "sidecar/src/chaos-drill-judgement.ts",
        "src/reliability/chaos_drill.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 161st batch A (2026-12-22): chaos drill judgement (stand-in ready gate, persisted counter increments across kill/restart, outage error present with pending queue preserved, recovery payload ok, disk-full classification with prior file intact, database lock busy with row count and integrity after release, per-scenario passed/failed with detail source, 300-char error truncation and round-half-even duration, report counts with ready/degraded tier) moved to TypeScript sole authority sidecar/src/chaos-drill-judgement.ts (IPC chaos.drill, global_legacy envelope); Python judgement deleted, src/reliability/chaos_drill.py is an adapter extracting typed facts only (probe outcomes, numeric kind plus decimal string, status enums, elapsed milliseconds), error/detail text and paths never cross IPC and are refilled locally; core unavailable fails closed and a contract failure is never swallowed as a failed scenario. Narrowing: stand-in IO, uuid/timestamps and ops ledger persistence stay Python.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/chaos-drill-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/reliability/chaos_drill.py"
      ],
      "wiring_status": "wired default on: chaos drill judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated metering verdict)",
      "jarvis_path": "src/dual_engine/cost_metering_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/cost_metering_judgement.py",
        "sidecar/src/cost-metering-judgement.ts",
        "src/cost/metering.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 162nd batch A (2026-12-22): cost metering judgement (mock metering env gate, mock usage record gate with enabled before negative-token before mock: prefix precedence, token int conversion precedence, savings comparison unknown-price selection in actual-then-baseline order with mock flag short-circuit and Python round-half-even 6-place costs, cap fuse bool coercion order with unknown-models fallback and unpriced note selection) moved to TypeScript sole authority sidecar/src/cost-metering-judgement.ts (IPC cost.metering, global_legacy envelope); Python judgement deleted, src/cost/metering.py is an adapter extracting typed facts only (env flag raw value, comparison/conversion/truthiness probe outcomes, float reprs), model names/bot ids/status passthrough values never cross IPC and are refilled locally, probe exceptions re-raised locally from the TS-selected source; core unavailable fails closed. Narrowing: price lookup, BillingEngine estimate, bot_cap_status, ledger write, uuid and Space resolution stay Python.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/cost-metering-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/cost/metering.py"
      ],
      "wiring_status": "wired default on: cost metering judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated suggest-C verdict)",
      "jarvis_path": "src/dual_engine/suggest_c_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/suggest_c_judgement.py",
        "sidecar/src/suggest-c-judgement.ts",
        "src/gateway/be_suggest_c.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 163rd batch A (2026-12-22): suggest-C judgement (export bundle verification problem selection/order and verified count, member checksum key ordering, plugin devkit scaffold slug shaping and package validation problem selection/order, email attachment metadata selection/truncation/mime precedence, calendar conflict overlap selection) moved to TypeScript sole authority sidecar/src/suggest-c-judgement.ts (IPC suggest.c, global_legacy envelope); Python judgement deleted, src/gateway/be_suggest_c.py is an adapter extracting typed facts only (probe outcomes, counts, lengths, comparison results), member names/filenames/titles/manifest values never cross IPC and are refilled locally, probe exceptions re-raised locally from the TS-selected source; core unavailable fails closed. Narrowing: webhook signing, browser isolation keys, zip/sha256 probes and permission-manifest normalisation stay Python.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/suggest-c-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/be_suggest_c.py"
      ],
      "wiring_status": "wired default on: suggest-C judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated github-digest verdict)",
      "jarvis_path": "src/dual_engine/github_digest_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/github_digest_judgement.py",
        "sidecar/src/github-digest-judgement.ts",
        "src/integrations/github_digest.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 164th batch A (2026-12-22): github-digest judgement (configured two-route selection with PAT short-circuit, status source/missing selection, digest target selection, per-repo error entries with last-error overwrite and ok/partial/error status, open counts and per-repo slice, Python int(number or 0) conversion, 300-char error cap) moved to TypeScript sole authority sidecar/src/github-digest-judgement.ts (IPC github.digest, global_legacy envelope); Python judgement deleted, src/integrations/github_digest.py is an adapter extracting typed facts only (probe outcomes, counts, lengths, per-char classes), repo names/titles/urls/error text never cross IPC and are refilled locally, probe exceptions re-raised locally from the TS-selected source; core unavailable fails closed. Narrowing: PAT/centre token, adapter network probes, shared centre-connected probe and status-dict skeleton stay Python.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/github-digest-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/integrations/github_digest.py"
      ],
      "wiring_status": "wired default on: github-digest judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated shell-cli verdict)",
      "jarvis_path": "src/dual_engine/shell_cli_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/shell_cli_judgement.py",
        "sidecar/src/shell-cli-judgement.ts",
        "src/cli/shell_commands.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 165th batch A (2026-12-22): shell CLI judgement (execute empty/record/unknown/call selection with handler exception wrapping, help target selection and category grouping with alias dedupe and sorting, history limit handling with Python slice semantics, set usage gate, agent/memory/health unimplemented selection, handle dispatch and exit-code selection, simple handler result shapes) moved to TypeScript sole authority sidecar/src/shell-cli-judgement.ts (IPC shell.cli, global_legacy envelope); Python judgement deleted, src/cli/shell_commands.py is an adapter extracting typed facts only (probe outcomes, counts, equality tokens, sort ranks), user command text/arguments/variable values/history originals never cross IPC and are refilled locally, probe exceptions re-raised locally from the TS-selected source; core unavailable fails closed. Narrowing: command registry data, argparse registration, REPL input/output and brand/version/clock/id probes stay Python.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/shell-cli-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/cli/shell_commands.py"
      ],
      "wiring_status": "wired default on: shell-cli judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated media-image verdict)",
      "jarvis_path": "src/dual_engine/media_image_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/media_image_judgement.py",
        "sidecar/src/media-image-judgement.ts",
        "src/media/providers.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 166th batch A (2026-12-22): media image judgement (generate prompt strip/empty gate, width/height int-conversion outcome and 256..1024 clamp, engine normalise outcome and unknown-engine gate, procedural/pollinations/auto dispatch with auto fallback marking and note truncation, pollinations seed inclusion and int conversion, request params shape, response content-type/size/image gates and format refill selection, palette keyword-order selection with rng fallback bound, night detection, provider registry rows, output-name digest length) moved to TypeScript sole authority sidecar/src/media-image-judgement.ts (IPC media.image, global_legacy envelope); Python judgement deleted, src/media/providers.py is an adapter extracting typed facts only (probe outcomes, counts, equality/containment tokens), prompt/error originals never cross IPC and are refilled locally, probe exceptions re-raised locally from the TS-selected source; core unavailable fails closed. Narrowing: httpx/PIL/hash/rng/clock/filesystem probes and rendering stay Python.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/media-image-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/media/providers.py"
      ],
      "wiring_status": "wired default on: media-image judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated media-video verdict)",
      "jarvis_path": "src/dual_engine/media_video_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/media_video_judgement.py",
        "sidecar/src/media-video-judgement.ts",
        "src/media/video.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 167th batch A (2026-12-22): media video judgement (source-image existence gate and evaluation order, duration/fps/zoom conversion outcomes and 1..30 / 12..30 / 1.0..1.5 clamps including nan/inf outcomes, ffmpeg/ffprobe availability gate order, source-image size gate, frames/step render plan with timeout and codec shape, ffmpeg failure gate and stderr cap, ffprobe stream selection and field conversion order, duration tolerance gate and engine name) moved to TypeScript sole authority sidecar/src/media-video-judgement.ts (IPC media.video, global_legacy envelope); Python judgement deleted, src/media/video.py is an adapter extracting typed facts only (probe outcomes, counts, equality tokens), path/error originals never cross IPC and are refilled locally, probe exceptions re-raised locally from the TS-selected source; core unavailable fails closed. Narrowing: shutil/PIL/subprocess/json/filesystem probes stay Python.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/media-video-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/media/video.py"
      ],
      "wiring_status": "wired default on: media-video judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated pdf-render verdict)",
      "jarvis_path": "src/dual_engine/pdf_render_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/pdf_render_judgement.py",
        "sidecar/src/pdf-render-judgement.ts",
        "src/common/pdf_render.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 168th batch A (2026-12-22): pdf render judgement (scale conversion and 0.5..3.0 range gate including nan/inf outcomes evaluated before opening the document, type/empty/20MB/%PDF- header gate order, engine unavailable tier, encrypted-password substring gate vs corrupt gate, page-count 0/300 gates, page-index conversion and range gate, render pixel int truncation and 40MP cap, status shape) moved to sidecar/src/pdf-render-judgement.ts (IPC pdf.render, global_legacy envelope); Python judgement in src/common/pdf_render.py deleted, adapter extracts typed facts only, PDF bytes and error originals never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, enterprise/ee untouched.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/pdf-render-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/pdf_render.py"
      ],
      "wiring_status": "wired default on: pdf-render judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated llm-json verdict)",
      "jarvis_path": "src/dual_engine/llm_json_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/llm_json_judgement.py",
        "sidecar/src/llm-json-judgement.ts",
        "src/common/llm_json.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 169th batch A (2026-12-22): llm json judgement (input type/empty gate, 1MB length cap gate, code fence stripping order, json-repair import order, array-first opener order, repaired result list/dict acceptance gate, three ValueError message selections) moved to sidecar/src/llm-json-judgement.ts (IPC llm.json, global_legacy envelope); Python judgement in src/common/llm_json.py deleted, adapter extracts typed facts only, model text and repaired values never cross IPC, json-repair repair algorithm stays Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, enterprise/ee untouched.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/llm-json-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/llm_json.py"
      ],
      "wiring_status": "wired default on: llm-json judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated barcode verdict)",
      "jarvis_path": "src/dual_engine/barcode_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/barcode_judgement.py",
        "sidecar/src/barcode-judgement.ts",
        "src/common/barcode_decode.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 170th batch A (2026-12-22): barcode judgement (input type/empty gate, 10MB size gate, true-format whitelist probe gate, 40MP pixel gate, engine-missing classification, decode failure wrapping, per-result empty-text skip / 4096-char truncation / unknown-format fallback / 32-result cap, status shape) moved to sidecar/src/barcode-judgement.ts (IPC barcode.decode, global_legacy envelope); Python judgement in src/common/barcode_decode.py deleted, adapter extracts typed facts only, image bytes and decoded text/format never cross IPC, zxing-cpp decode and Pillow parsing stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, enterprise/ee untouched.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/barcode-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/barcode_decode.py"
      ],
      "wiring_status": "wired default on: barcode judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated intel budget verdict)",
      "jarvis_path": "src/dual_engine/intel_budget_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/intel_budget_judgement.py",
        "sidecar/src/intel-budget-judgement.ts",
        "src/intel/models.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 171st batch A (2026-12-22): intel budget judgement (reserve_repo/reserve_api_call exhaustion gates and increment plan, consume_tokens negative and over-quota gates, as_dict shape/key order) moved to sidecar/src/intel-budget-judgement.ts (IPC intel.budget, global_legacy envelope); Python judgement in src/intel/models.py deleted, adapter extracts typed facts only, budget values and token count never cross IPC, dataclass state and probes stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, enterprise/ee untouched.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/intel-budget-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/intel/models.py"
      ],
      "wiring_status": "wired default on: intel-budget judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated system jobs verdict)",
      "jarvis_path": "src/dual_engine/system_jobs_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/system_jobs_judgement.py",
        "sidecar/src/system-jobs-judgement.ts",
        "src/tasks/system_jobs.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 172nd batch A (2026-12-22): system jobs judgement (naive/aware UTC branch, recovery slot floor division and int conversion, slot start product, job key prefixes, next daily UTC run audit 03:30/redteam 04:10 with exact-time roll, handler self-renewal next-slot/own-date max derivations) moved to sidecar/src/system-jobs-judgement.ts (IPC system.jobs, global_legacy envelope); Python judgement in src/tasks/system_jobs.py deleted, adapter extracts typed facts only, datetime probes/scheduler/job bodies/audit stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, enterprise/ee untouched.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/system-jobs-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/system_jobs.py"
      ],
      "wiring_status": "wired default on: system-jobs judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated intel weekly verdict)",
      "jarvis_path": "src/dual_engine/intel_weekly_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/intel_weekly_judgement.py",
        "sidecar/src/intel-weekly-judgement.ts",
        "src/intel/scheduling.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 173rd batch A (2026-12-22): intel weekly scheduling judgement (+7 day next run, ISO-week job key, seed/execute now-source choice, scheduler clock branch, allow-network explicit/environment gate, report stamp filename, no-tracked-repos skipped summary shape) moved to sidecar/src/intel-weekly-judgement.ts (IPC intel.weekly, global_legacy envelope); Python judgement in src/intel/scheduling.py deleted, adapter extracts typed facts only, datetime probes/scheduler/scan body/budget/store/report rendering counts stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, enterprise/ee untouched.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/intel-weekly-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/intel/scheduling.py"
      ],
      "wiring_status": "wired default on: intel-weekly judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "JARVIS_PAPERCLIP_DISPATCH_ENABLED (default on; explicit 0/false/off/no rolls back: wiring pass-through, direct calls raise)",
      "jarvis_path": "src/integrations/paperclip/task_dispatch.py",
      "jarvis_paths": [
        "src/integrations/paperclip/task_dispatch.py",
        "src/gateway/tasks_api.py",
        "src/gateway/team.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Tier1-C (2026-12-22): wake queue + atomic execution claim + admission/settlement + silent-run watchdog behaviour re-implemented in Python/SQLite (no verbatim copy, no upstream code executed, no Postgres/company/task/chat body, Board UI, account auth, CLI/telemetry or cloud paths taken). Upstream companyId adapted to Jarvis space_id on every row (empty = explicitly unbound global_legacy); approval gate added (pending/human_hold claim refused, wake stays queued, dispatch never bypasses approval); process run-admission close gate re-checked inside the claim transaction with rollback; predecessor-still-executing defers instead of double-running; wake coalescing with force_fresh boundary; task-retry idempotency keys stay unique after settlement. Wired into tasks retry endpoint (concurrent double retry 409), team market claim/claim-next/auto-assign wake enqueue, and tasks wake/dispatch/status endpoints.",
      "notice_file": null,
      "port_type": "Python/SQLite mechanism port; no verbatim copy",
      "upstream_paths": [
        "packages/db/src/schema/agent_wakeup_requests.ts",
        "packages/db/src/schema/execution_admissions.ts",
        "server/src/services/heartbeat/queue.ts",
        "server/src/services/heartbeat/run-admission.ts",
        "server/src/services/task-admission.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/ai_management.py",
        "src/gateway/main.py",
        "src/gateway/tasks_api.py",
        "src/gateway/team.py",
        "src/tasks/local_handlers.py"
      ],
      "wiring_status": "wired default on: task wake/dispatch anti-duplicate execution"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated cost anomaly job verdict)",
      "jarvis_path": "src/dual_engine/cost_anomaly_job_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/cost_anomaly_job_judgement.py",
        "sidecar/src/cost-anomaly-job-judgement.ts",
        "src/tasks/cost_anomaly_job.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 174th batch A (2026-12-22): daily cost anomaly job slot judgement (naive/aware UTC branch, daily slot floor division and int conversion, job key prefix, next-slot +1 start and run_at <= naive_now roll-forward, enqueue/seed plan, summary shape and audit event/status, seed job_id int conversion) moved to sidecar/src/cost-anomaly-job-judgement.ts (IPC cost.anomaly_job, global_legacy envelope); Python judgement in src/tasks/cost_anomaly_job.py deleted, adapter extracts typed facts only, datetime probes/scheduler/usage rows/scan-pause body/audit ledger stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, enterprise/ee untouched.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/cost-anomaly-job-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/cost_anomaly_job.py"
      ],
      "wiring_status": "wired default on: cost-anomaly-job judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated tick trigger verdict)",
      "jarvis_path": "src/dual_engine/tick_trigger_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/tick_trigger_judgement.py",
        "sidecar/src/tick-trigger-judgement.ts",
        "src/tasks/timing_trigger.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 175th batch A (2026-12-22): tick trigger judgement (interval finite-and-positive gate, already-started guard, APScheduler job defaults/replace-existing/immediate-first-tick start plan, version-source fallback, job error classification, shutdown plan, running verdict, health status shape and next-run selection) moved to TS sole authority sidecar/src/tick-trigger-judgement.ts (IPC scheduler.tick_trigger, global_legacy envelope); Python judgement in src/tasks/timing_trigger.py deleted, adapter extracts typed facts only, probes/APScheduler/callback/error sink stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/tick-trigger-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/timing_trigger.py"
      ],
      "wiring_status": "wired default on: tick-trigger judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated interval chain verdict)",
      "jarvis_path": "src/dual_engine/interval_chain_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/interval_chain_judgement.py",
        "sidecar/src/interval-chain-judgement.ts",
        "src/tasks/local_handlers.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 176th batch A (2026-12-22): interval chain judgement (time-slot derivation floor(epoch / interval), slot-derived job_key %g segment, slot start epoch, next strictly-future slot, seed slot choice, surviving-chain eligibility and per-handler minimum interval gate) moved to TS sole authority sidecar/src/interval-chain-judgement.ts (IPC scheduler.interval_chain, global_legacy envelope); Python judgement in src/tasks/local_handlers.py deleted, adapter extracts typed facts only, probes/scheduler/enqueue/converge/audit stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/interval-chain-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/local_handlers.py"
      ],
      "wiring_status": "wired default on: interval-chain judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated daily run verdict)",
      "jarvis_path": "src/dual_engine/daily_run_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/daily_run_judgement.py",
        "sidecar/src/daily-run-judgement.ts",
        "src/tasks/reminder_time.py",
        "src/tasks/local_handlers.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 177th batch A (2026-12-22): daily run judgement (next local hour:minute run with naive-as-UTC and exactly-at-target rollover, hour/minute conversion-then-range validation order, per-day job_key date suffix, seed now-source choice) moved to TS sole authority sidecar/src/daily-run-judgement.ts (IPC scheduler.daily_run, global_legacy envelope); Python judgement in src/tasks/local_handlers.py and src/tasks/reminder_time.py deleted, adapter extracts typed facts only, probes/scheduler/enqueue/job bodies stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/daily-run-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/reminder_time.py"
      ],
      "wiring_status": "wired default on: daily-run judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated task priority verdict)",
      "jarvis_path": "src/dual_engine/task_priority_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/task_priority_judgement.py",
        "sidecar/src/task-priority-judgement.ts",
        "src/common/task_priority.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 179th batch A (2026-12-22): task priority judgement (normalize None/bool gate and two strict error shapes, numeric tiers >=9/7/4, text four tiers plus urgent/normal aliases, effective base fallback, created truthiness gate, now source selection, float conversion order, max(0, wait) clamp, 4h aging floor-division promotion capped at critical, sort key negated rank/epoch-or-inf/tie selection) moved to TS sole authority sidecar/src/task-priority-judgement.ts (IPC task.priority, global_legacy envelope); Python judgement in src/common/task_priority.py deleted, adapter executes TS phase steps and extracts typed facts only, exported constants/SQL ordering mirrors/clock stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/task-priority-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/task_priority.py"
      ],
      "wiring_status": "wired default on: task-priority judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated OCR verdict)",
      "jarvis_path": "src/dual_engine/ocr_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/ocr_judgement.py",
        "sidecar/src/ocr-judgement.ts",
        "src/ocr/__init__.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 181st batch A (2026-12-22): OCR judgement (status engine/install-hint/note selection, image empty/size/probe/pixel gate order, engine-absent gate, decode-failure gate, per-line empty skip, privacy-count accumulation, phone_available short-circuit source, box bounding-rect index selection, confidence error source, result engine/needs_review constants) moved to TS sole authority sidecar/src/ocr-judgement.ts (IPC ocr.judgement, global_legacy envelope); Python judgement in src/ocr/__init__.py deleted, adapter probes in old order and extracts typed facts only, RapidOCR engine/probe_image/screen-privacy masking stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/ocr-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ocr/__init__.py"
      ],
      "wiring_status": "wired default on: ocr judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated diarization verdict)",
      "jarvis_path": "src/dual_engine/diarization_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/diarization_judgement.py",
        "sidecar/src/diarization-judgement.ts",
        "src/voice/diarization.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 182nd batch A (2026-12-22): diarization judgement (model-path env/default selection with is_file/non-empty gates, engine presence, status available/engine/hint/note selection, diarize empty/size/num_speakers/available gate order, turn end>start keep/drop, assign overlap-max first-wins with honest None speaker) moved to TS sole authority sidecar/src/diarization-judgement.ts (IPC voice.diarization, global_legacy envelope); Python judgement in src/voice/diarization.py deleted, adapter probes in old order and extracts typed facts only, sherpa-onnx engine/audio decode/model files stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/diarization-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/voice/diarization.py"
      ],
      "wiring_status": "wired default on: diarization judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated audio decode verdict)",
      "jarvis_path": "src/dual_engine/audio_decode_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/audio_decode_judgement.py",
        "sidecar/src/audio-decode-judgement.ts",
        "src/voice/audio_decode.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 183rd batch A (2026-12-22): audio decode judgement (engine-missing refusal, empty-recording gate, container-open failure wrapping, no-audio-stream gate, decoded-sample hard cap, decode-failure ValueError passthrough vs wrapping, empty-samples gate, single/concat chunk selection) moved to TS sole authority sidecar/src/audio-decode-judgement.ts (IPC voice.audio_decode, global_legacy envelope); Python judgement in src/voice/audio_decode.py deleted, adapter probes in old order and extracts typed facts only, PyAV decoding/libswresample resampling/numpy assembly stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/audio-decode-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/voice/audio_decode.py"
      ],
      "wiring_status": "wired default on: audio decode judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated tts verdict)",
      "jarvis_path": "src/dual_engine/tts_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/tts_judgement.py",
        "sidecar/src/tts-judgement.ts",
        "src/voice/tts.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 184th batch A (2026-12-22): tts judgement (sentence-boundary splitting, ONNX model-set first-complete selection, tts_status engine selection with voice-list fallback and install-hint selection, text check gates, speed range gate, engine dispatch, Kokoro version selection and misaki/engine failure wrapping, torch empty-chunks gate) moved to TS sole authority sidecar/src/tts-judgement.ts (IPC voice.tts, global_legacy envelope); Python judgement in src/voice/tts.py deleted, adapter probes in old order and extracts typed facts only, Kokoro/misaki/numpy synthesis stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/tts-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/voice/tts.py"
      ],
      "wiring_status": "wired default on: tts judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated session lifecycle verdict)",
      "jarvis_path": "src/dual_engine/session_lifecycle_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/session_lifecycle_judgement.py",
        "sidecar/src/session-lifecycle-judgement.ts",
        "src/integrations/hermes/session_lifecycle.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 187th batch A (2026-12-22): session lifecycle judgement (env flag parsing, title-source validation, auto-title allowance, next-title lineage slot selection, activity-label/end-reason whitespace collapse + strip + cap (+ default), safe filename component sanitise + strip + cap + hash-suffix selection) moved to TS sole authority sidecar/src/session-lifecycle-judgement.ts (IPC session.lifecycle, global_legacy envelope); Python judgement in src/integrations/hermes/session_lifecycle.py deleted, adapter probes in old order and extracts typed facts only, env/iteration probes and hashlib digest stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/session-lifecycle-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/integrations/hermes/session_lifecycle.py"
      ],
      "wiring_status": "wired default on: session lifecycle judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated brand verdict)",
      "jarvis_path": "src/dual_engine/brand_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/brand_judgement.py",
        "sidecar/src/brand-judgement.ts",
        "src/brand.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 188th batch A (2026-12-22): brand judgement (workspace-settings dict-or-empty selection, workspace-name whitespace collapse + empty/cap validation, custom/default name-source + customized + lockup-form selection, english-name choice on rename) moved to TS sole authority sidecar/src/brand-judgement.ts (IPC brand.judgement, global_legacy envelope); Python judgement in src/brand.py deleted, adapter probes in old order and extracts typed facts only, file/JSON probes and atomic write stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/brand-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/brand.py"
      ],
      "wiring_status": "wired default on: brand judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated vad verdict)",
      "jarvis_path": "src/dual_engine/vad_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/vad_judgement.py",
        "sidecar/src/vad-judgement.ts",
        "src/voice/vad.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 186th batch A (2026-12-22): vad judgement (model-path env/default selection, vad_status three-tier selection with detail/engine strings, RMS-fallback speech threshold comparison, sherpa Silero config constants, sherpa feed/detected verdict, factory choice with construction-failure fallback) moved to TS sole authority sidecar/src/vad-judgement.ts (IPC voice.vad, global_legacy envelope); Python judgement in src/voice/vad.py deleted, adapter probes in old order and extracts typed facts only, numpy RMS computation/sherpa-onnx engine/filesystem probes stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/vad-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/voice/vad.py"
      ],
      "wiring_status": "wired default on: vad judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated stt verdict)",
      "jarvis_path": "src/dual_engine/stt_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/stt_judgement.py",
        "sidecar/src/stt-judgement.ts",
        "src/voice/stt.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 185th batch A (2026-12-22): stt judgement (model-name and language fallback, audio suffix/empty/size gates, stt_status engine selection with install-hint and note selection, transcribe dispatch and unavailable refusal, timestamped-segments gate, model-load failure classification, segment collection filtering and time clamping, PyAV TypeError wav-fallback judgement, whisper.cpp model gate / return-code / text selection) moved to TS sole authority sidecar/src/stt-judgement.ts (IPC voice.stt, global_legacy envelope); Python judgement in src/voice/stt.py deleted, adapter probes in old order and extracts typed facts only, faster-whisper/whisper.cpp recognition stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/stt-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/voice/stt.py"
      ],
      "wiring_status": "wired default on: stt judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated voice translate verdict)",
      "jarvis_path": "src/dual_engine/voice_translate_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/voice_translate_judgement.py",
        "sidecar/src/voice-translate-judgement.ts",
        "src/voice/translate.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 180th batch A (2026-12-22): voice translate judgement (cleaned-text empty gate and 5000-char cap, target empty gate, source auto fallback, provider resolution order, provider absent/mock-class gate, empty chat reply gate, model fallback, tier constant, segments resolve-provider-before-iterating gate) moved to TS sole authority sidecar/src/voice-translate-judgement.ts (IPC voice.translate, global_legacy envelope); Python judgement in src/voice/translate.py deleted, adapter executes TS phase steps and extracts typed facts only, provider resolution/chat probe/message assembly/TranscriptSegment stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/voice-translate-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/voice/translate.py"
      ],
      "wiring_status": "wired default on: voice-translate judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated reminder settings verdict)",
      "jarvis_path": "src/dual_engine/reminder_settings_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/reminder_settings_judgement.py",
        "sidecar/src/reminder-settings-judgement.ts",
        "src/tasks/reminders.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 178th batch A (2026-12-22): reminder settings judgement (validation step order, quiet_enabled truthy word table, minutes range, HH:MM format and valid-time range, hhmm formatting, missed_threshold_hours range and Python round-to-minutes, unknown-key rejection, dual-source overwrite order, settings shape and noop/updated outcome) moved to TS sole authority sidecar/src/reminder-settings-judgement.ts (IPC reminder.settings, global_legacy envelope); Python judgement in src/tasks/reminders.py deleted, adapter executes TS plan steps and extracts typed facts only, SQLite settings store/audit/scheduler/notification stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/reminder-settings-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/reminders.py"
      ],
      "wiring_status": "wired default on: reminder-settings judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated frontmatter verdict)",
      "jarvis_path": "src/dual_engine/skill_frontmatter_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/skill_frontmatter_judgement.py",
        "sidecar/src/skill-frontmatter-judgement.ts",
        "src/common/skill_frontmatter.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 189th batch A (2026-12-22): skill frontmatter judgement (first-line boundary decision, split-failure mapping, load-error classification, none/empty/error/ok status and error-text selection, body-source selection) moved to TS sole authority sidecar/src/skill-frontmatter-judgement.ts (IPC skill.frontmatter, global_legacy envelope); Python judgement in src/common/skill_frontmatter.py deleted, adapter probes in old order and extracts typed facts only, python-frontmatter/PyYAML hardened parsing stays Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/skill-frontmatter-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/skill_frontmatter.py"
      ],
      "wiring_status": "wired default on: skill frontmatter judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated name verdict)",
      "jarvis_path": "src/dual_engine/name_clean_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/name_clean_judgement.py",
        "sidecar/src/name-clean-judgement.ts",
        "src/common/name_clean.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 190th batch A (2026-12-22): required-name clean judgement (empty-after-strip decision, length-limit decision, control-character gate, error-text selection and precedence) moved to TS sole authority sidecar/src/name-clean-judgement.ts (IPC name.clean, global_legacy envelope); Python judgement in src/common/name_clean.py deleted, adapter probes in old order and extracts typed facts only, name text and label never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/name-clean-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/name_clean.py"
      ],
      "wiring_status": "wired default on: required-name clean judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated datetime verdict)",
      "jarvis_path": "src/dual_engine/datetime_tool_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/datetime_tool_judgement.py",
        "sidecar/src/datetime-tool-judgement.ts",
        "src/ai/tools/builtin.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 191st batch A (2026-12-22): datetime-tool judgement (operation dispatch order, missing-date use-now decision, diff/parse required gates and error selection, diff direction) moved to TS sole authority sidecar/src/datetime-tool-judgement.ts (IPC datetime.tool, global_legacy envelope); Python judgement in src/ai/tools/builtin.py DateTimeTool deleted, adapter probes in old order and extracts typed facts only, operation and date text never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/datetime-tool-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/tools/builtin.py"
      ],
      "wiring_status": "wired default on: datetime-tool judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated file-type verdict)",
      "jarvis_path": "src/dual_engine/knowledge_filetype_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/knowledge_filetype_judgement.py",
        "sidecar/src/knowledge-filetype-judgement.ts",
        "src/ai/knowledge/text.py",
        "src/ai/knowledge/service.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 192nd batch A (2026-12-22): knowledge file-type judgement (suffix to MIME mapping and unknown fallback, supported-suffix gate and error selection, delegated/image/defensive extraction branch, supported type list) moved to TS sole authority sidecar/src/knowledge-filetype-judgement.ts (IPC knowledge.filetype, global_legacy envelope); Python judgement in src/ai/knowledge/text.py and service.py deleted, adapter probes suffix locally and passes suffix only, filename never crosses IPC, extraction/image-size/tokenising stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/knowledge-filetype-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/knowledge/text.py"
      ],
      "wiring_status": "wired default on: knowledge-filetype judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated memory verdict)",
      "jarvis_path": "src/dual_engine/memory_tool_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/memory_tool_judgement.py",
        "sidecar/src/memory-tool-judgement.ts",
        "src/ai/tools/builtin.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 193rd batch A (2026-12-22): memory-tool judgement (operation dispatch order, per-operation required-field gates and error selection, get found verdict, priority value/str form) moved to TS sole authority sidecar/src/memory-tool-judgement.ts (IPC memory.tool, global_legacy envelope); Python judgement in src/ai/tools/builtin.py MemoryTool deleted, adapter probes in old order and extracts typed facts only, operation and content/item/query text never cross IPC, working-memory execution stays Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/memory-tool-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/tools/builtin.py"
      ],
      "wiring_status": "wired default on: memory-tool judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated file verdict)",
      "jarvis_path": "src/dual_engine/file_tool_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/file_tool_judgement.py",
        "sidecar/src/file-tool-judgement.ts",
        "src/ai/tools/builtin.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 194th batch A (2026-12-22): file-tool judgement (path-escape gate selection, operation dispatch order, per-operation gates and error selection, exists triple-probe form, list entry type/size form, exact size/max_size comparison) moved to TS sole authority sidecar/src/file-tool-judgement.ts (IPC file.tool, global_legacy envelope); Python judgement in src/ai/tools/builtin.py FileTool deleted, adapter probes in old order and extracts typed facts only, path and file content never cross IPC, filesystem execution stays Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/file-tool-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/tools/builtin.py"
      ],
      "wiring_status": "wired default on: file-tool judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated code-runner verdict)",
      "jarvis_path": "src/dual_engine/code_runner_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/code_runner_judgement.py",
        "sidecar/src/code-runner-judgement.ts",
        "src/ai/tools/builtin.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 195th batch A (2026-12-22): code-runner judgement (timeout clamp selection evaluated twice, backend availability gate and reason fallback form, execution outcome dispatch with message fallback form, result form selection) moved to TS sole authority sidecar/src/code-runner-judgement.ts (IPC code.runner, global_legacy envelope); Python judgement in src/ai/tools/builtin.py CodeRunnerTool deleted, adapter probes in old order and extracts typed facts only, code/Space id/output never cross IPC, sandbox execution stays Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/code-runner-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/tools/builtin.py"
      ],
      "wiring_status": "wired default on: code-runner judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated research-tool verdict)",
      "jarvis_path": "src/dual_engine/research_tool_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/research_tool_judgement.py",
        "sidecar/src/research-tool-judgement.ts",
        "src/ai/tools/builtin.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 196th batch A (2026-12-22): research-tool judgement (web enabled gate, report ok gate with error fallback form, knowledge available gate with reason fallback form for both knowledge tools) moved to TS sole authority sidecar/src/research-tool-judgement.ts (IPC research.tool, global_legacy envelope); Python judgement in src/ai/tools/builtin.py WebResearchTool/KnowledgeSearchTool/KnowledgeIngestTool deleted, adapters probe in old order and extract typed facts only, query/text/title/result content never cross IPC, web/knowledge retrieval stays Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/research-tool-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/tools/builtin.py"
      ],
      "wiring_status": "wired default on: research-tool judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated media-tool verdict)",
      "jarvis_path": "src/dual_engine/media_tool_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/media_tool_judgement.py",
        "sidecar/src/media-tool-judgement.ts",
        "src/ai/tools/media_tools.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 197th batch A (2026-12-22): media-tool judgement (image prompt/size/explicit-out/seed/engine/fallback gates, video duration/range/source gates) moved to TS sole authority sidecar/src/media-tool-judgement.ts (IPC media.tool, global_legacy envelope); Python judgement in src/ai/tools/media_tools.py image_generate/video_generate deleted, adapter probes in old order staged and extracts typed facts only, prompt/path/engine text never cross IPC, path containment and generation stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/media-tool-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/tools/media_tools.py"
      ],
      "wiring_status": "wired default on: media-tool judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated plugin-tool verdict)",
      "jarvis_path": "src/dual_engine/plugin_tool_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/plugin_tool_judgement.py",
        "sidecar/src/plugin-tool-judgement.ts",
        "src/ai/tools/plugin_tools.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 198th batch A (2026-12-22): plugin-tool judgement (seven plugin utility wrappers: fallback selection forms, operation/algorithm dispatch and allowlist gates, empty gates, float/int conversion gates, UUID version allowlist and generate failure form, slug max_length gate) moved to TS sole authority sidecar/src/plugin-tool-judgement.ts (IPC plugin.tool, global_legacy envelope); Python judgement in src/ai/tools/plugin_tools.py deleted, adapter probes in old order staged and extracts typed facts only, text/title/unit/timezone strings never cross IPC, plugin execution and JSON dumping stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/plugin-tool-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/tools/plugin_tools.py"
      ],
      "wiring_status": "wired default on: plugin-tool judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated builtin-wrapper verdict)",
      "jarvis_path": "src/dual_engine/builtin_wrapper_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/builtin_wrapper_judgement.py",
        "sidecar/src/builtin-wrapper-judgement.ts",
        "src/ai/tools/plugin_tools.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 200th batch A (2026-12-22): builtin-wrapper judgement (calculate/knowledge_search/knowledge_ingest/web_search wrapper fallback selection forms, stripped empty gates with per-tool prompts, int(top_k/max_results) conversion gates, title strip-or-None form, result.ok outcome gate with per-tool failure prefixes) moved to TS sole authority sidecar/src/builtin-wrapper-judgement.ts (IPC builtin.wrapper, global_legacy envelope); Python judgement in src/ai/tools/plugin_tools.py deleted, adapter probes in old order staged and extracts typed facts only, expression/query/text/title strings never cross IPC, builtin execution and _dump stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/builtin-wrapper-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/tools/plugin_tools.py"
      ],
      "wiring_status": "wired default on: builtin-wrapper judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated byte-format verdict)",
      "jarvis_path": "src/dual_engine/byte_format_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/byte_format_judgement.py",
        "sidecar/src/byte-format-judgement.ts",
        "src/common/byte_format.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 201st batch A (2026-12-22): byte-format judgement (decimals gate, finite non-negative value gate, 1024-base unit selection in the rich log-magnitude form, places selection, half-even fixed-point rendering) moved to TS sole authority sidecar/src/byte-format-judgement.ts (IPC byte.format, global_legacy envelope); Python judgement in src/common/byte_format.py deleted, adapter probes in old order staged and extracts typed facts only, error text refilled locally, rich no longer imported on this path, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/byte-format-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/byte_format.py"
      ],
      "wiring_status": "wired default on: byte-format judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated csv-guard verdict)",
      "jarvis_path": "src/dual_engine/csv_guard_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/csv_guard_judgement.py",
        "sidecar/src/csv-guard-judgement.ts",
        "src/common/csv_guard.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 202nd batch A (2026-12-23): csv-guard judgement (leading = + - @ tab CR text neutralised with a single-quote prefix on export, safe text and non-text values pass through unchanged) moved to TS sole authority sidecar/src/csv-guard-judgement.ts (IPC csv.guard, global_legacy envelope); Python judgement in src/common/csv_guard.py deleted, adapter probes in old order and extracts typed facts only, cell text never crosses IPC, quote concatenation stays local, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/csv-guard-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/csv_guard.py"
      ],
      "wiring_status": "wired default on: csv-guard judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated pkce-verifier verdict)",
      "jarvis_path": "src/dual_engine/pkce_verifier_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/pkce_verifier_judgement.py",
        "sidecar/src/pkce-verifier-judgement.ts",
        "src/common/pkce.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 203rd batch A (2026-12-23): pkce-verifier judgement (RFC 7636 code_verifier is a string of 43-128 unreserved characters, anything else refused before any S256 challenge is produced) moved to TS sole authority sidecar/src/pkce-verifier-judgement.ts (IPC pkce.verifier, global_legacy envelope); Python judgement in src/common/pkce.py deleted, adapter probes in old order and extracts typed facts only, verifier itself never crosses IPC, Authlib S256 computation and secrets generation stay local, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/pkce-verifier-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/pkce.py"
      ],
      "wiring_status": "wired default on: pkce-verifier judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated multipart-form verdict)",
      "jarvis_path": "src/dual_engine/multipart_form_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/multipart_form_judgement.py",
        "sidecar/src/multipart-form-judgement.ts",
        "src/common/multipart_form.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 205th batch A (2026-12-23): multipart-form judgement (empty field set refused, per-field name/value-kind/filename/content-type shape checks in legacy order, top-level Content-Disposition filename NUL gate) moved to TS sole authority sidecar/src/multipart-form-judgement.ts (IPC multipart.form, global_legacy envelope); Python judgement in src/common/multipart_form.py deleted, adapter probes in old order staged per field and extracts typed facts only, field names/filenames/values/content-type text never cross IPC, requests-toolbelt encoding stays local, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/multipart-form-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/multipart_form.py"
      ],
      "wiring_status": "wired default on: multipart-form judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated canary-gate verdict)",
      "jarvis_path": "src/dual_engine/canary_gate_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/canary_gate_judgement.py",
        "sidecar/src/canary-gate-judgement.ts",
        "src/common/canary_gate.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 206th batch A (2026-12-23): canary-gate judgement (rollout_pct non-bool number in 0..100, error_rate/max_error_rate/samples/min_samples each non-bool number >= 0 in legacy order, insufficient samples holds, error rate above gate rolls back, otherwise promotes, bypasses_release_gate always false) moved to TS sole authority sidecar/src/canary-gate-judgement.ts (IPC canary.gate, global_legacy envelope); Python judgement in src/common/canary_gate.py deleted, adapter probes in old order staged rollout-first then all four decide fields and extracts typed facts only, channel names never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/canary-gate-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/canary_gate.py"
      ],
      "wiring_status": "wired default on: canary-gate judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated capacity-budget verdict)",
      "jarvis_path": "src/dual_engine/capacity_budget_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/capacity_budget_judgement.py",
        "sidecar/src/capacity-budget-judgement.ts",
        "src/common/capacity_budget.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 207th batch A (2026-12-23): capacity-budget judgement (every budget a non-bool positive number, uncollected usage skipped, collected usage a non-bool number >= 0, usage above budget breaches, usage at or above budget * 0.9 warns, any breach blocks, else any warning throttles, else allow) moved to TS sole authority sidecar/src/capacity-budget-judgement.ts (IPC capacity.budget, global_legacy envelope); Python judgement in src/common/capacity_budget.py deleted, adapter probes in old order staged per entry and extracts typed facts only, metric names never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/capacity-budget-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/capacity_budget.py"
      ],
      "wiring_status": "wired default on: capacity-budget judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated disk-full verdict)",
      "jarvis_path": "src/dual_engine/disk_full_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/disk_full_judgement.py",
        "sidecar/src/disk-full-judgement.ts",
        "src/common/disk_pressure.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 208th batch A (2026-12-23): disk-full judgement (None false, AuditDiskFullError type name true, sqlite primary code FULL true / IOERR only with disk-full text and otherwise false outright, errno ENOSPC / EDQUOT true, else disk-full substrings decide) moved to TS sole authority sidecar/src/disk-full-judgement.ts (IPC disk.full, global_legacy envelope); Python judgement in src/common/disk_pressure.py deleted, adapter probes in old order staged per phase and extracts typed facts only, exception text never crosses IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/disk-full-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/disk_pressure.py"
      ],
      "wiring_status": "wired default on: disk-full judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated date-shape verdict)",
      "jarvis_path": "src/dual_engine/date_shape_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/date_shape_judgement.py",
        "sidecar/src/date-shape-judgement.ts",
        "src/common/date_parse.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 204th batch A (2026-12-23): date-shape judgement (only complete year-month-day strings pass, routed dayfirst for the legacy slash d/m/Y shape and yearfirst for ISO / Y/M/D / compact YYYYMMDD / month-name shapes, everything else refused before dateutil ever sees it) moved to TS sole authority sidecar/src/date-shape-judgement.ts (IPC date.shape, global_legacy envelope); Python judgement in src/common/date_parse.py deleted, adapter probes in old order and extracts typed facts only, date text itself never crosses IPC, dateutil parsing and aware-to-UTC conversion stay local, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/date-shape-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/date_parse.py"
      ],
      "wiring_status": "wired default on: date-shape judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated deep-research-tool verdict)",
      "jarvis_path": "src/dual_engine/deep_research_tool_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/deep_research_tool_judgement.py",
        "sidecar/src/deep-research-tool-judgement.ts",
        "src/ai/tools/deep_research_tools.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 199th batch A (2026-12-22): deep-research-tool judgement (question/q fallback selection form, stripped empty gate, max_rounds/max_results int gates with failure defaults, report outcome status and error inclusion gate) moved to TS sole authority sidecar/src/deep-research-tool-judgement.ts (IPC deep_research.tool, global_legacy envelope); Python judgement in src/ai/tools/deep_research_tools.py deleted, adapter probes in old order staged and extracts typed facts only, question string never crosses IPC, orchestrator run and report formatting stay Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/deep-research-tool-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/tools/deep_research_tools.py"
      ],
      "wiring_status": "wired default on: deep-research-tool judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated semver verdict)",
      "jarvis_path": "src/dual_engine/semver_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/semver_judgement.py",
        "sidecar/src/semver-judgement.ts",
        "src/common/semver.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 209th batch A (2026-12-23): strict semver parsing plus rollback legacy-target judgement (strict MAJOR.MINOR.PATCH canonical-form equality over PEP 440, full PEP 440 order comparison, unknown or unparseable conservatively legacy) moved to TS sole authority sidecar/src/semver-judgement.ts (IPC semver.judgement, global_legacy envelope); Python judgement in src/common/semver.py deleted, adapter probes in old order and extracts typed facts only, original text never crosses IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/semver-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/semver.py"
      ],
      "wiring_status": "wired default on: semver judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated DR readiness verdict)",
      "jarvis_path": "src/dual_engine/dr_readiness_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/dr_readiness_judgement.py",
        "sidecar/src/dr-readiness-judgement.ts",
        "src/backup/dr_readiness.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 210th batch A (2026-12-23): DR readiness judgement (status dict gate, no-local-backup/stale/unencrypted high findings, local_ready, restore-drill and offsite medium findings, ready only when local and offsite) moved to TS sole authority sidecar/src/dr-readiness-judgement.ts (IPC dr.readiness, global_legacy envelope); Python judgement in src/backup/dr_readiness.py deleted, adapter probes in old order staged and extracts typed facts only, status payload never crosses IPC, clock stays Python data plane, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/dr-readiness-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/backup/dr_readiness.py"
      ],
      "wiring_status": "wired default on: dr readiness judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated causal/sandbox verdict)",
      "jarvis_path": "src/dual_engine/causal_world_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/causal_world_judgement.py",
        "sidecar/src/causal-world-judgement.ts",
        "src/intelligence/causal_world.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 211th batch A (2026-12-23): causal identifiability guard and deterministic state sandbox verdicts moved to TS sole authority sidecar/src/causal-world-judgement.ts (IPC causal.world, real Space envelope, global_legacy only for an invalid Space claim the core refuses); Python judgement in src/intelligence/causal_world.py deleted, adapter probes in old order staged and extracts typed facts only, edge names/state keys/payload text never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/causal-world-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/intelligence/causal_world.py"
      ],
      "wiring_status": "wired default on: causal world judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated conflict/free-slot verdict)",
      "jarvis_path": "src/dual_engine/office_scheduling_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/office_scheduling_judgement.py",
        "sidecar/src/office-scheduling-judgement.ts",
        "src/office/scheduling.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 212th batch A (2026-12-23): office scheduling conflict/free-slot verdicts moved to TS sole authority sidecar/src/office-scheduling-judgement.ts (IPC office.scheduling, real Space envelope, global_legacy only for an invalid Space claim the core refuses); Python judgement in src/office/scheduling.py deleted, adapter probes in old order staged and extracts typed facts only, event ids/titles/owner strings never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/office-scheduling-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/office/scheduling.py"
      ],
      "wiring_status": "wired default on: office scheduling judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated alignment verdict)",
      "jarvis_path": "src/dual_engine/office_meeting_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/office_meeting_judgement.py",
        "sidecar/src/office-meeting-judgement.ts",
        "src/office/meeting_minutes.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 213th batch A (2026-12-23): office meeting alignment verdicts moved to TS sole authority sidecar/src/office-meeting-judgement.ts (IPC office.meeting, real Space envelope, global_legacy only for an invalid Space claim the core refuses); Python judgement in src/office/meeting_minutes.py deleted, adapter probes in old order staged and extracts typed facts only, transcript text/speaker names/titles never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/office-meeting-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/office/meeting_minutes.py"
      ],
      "wiring_status": "wired default on: office meeting judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated doc-comment verdict)",
      "jarvis_path": "src/dual_engine/office_doc_comments_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/office_doc_comments_judgement.py",
        "sidecar/src/office-doc-comments-judgement.ts",
        "src/office/doc_comments.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 214th batch A (2026-12-23): office doc-comment input verdicts moved to TS sole authority sidecar/src/office-doc-comments-judgement.ts (IPC office.doc_comments, real Space envelope, global_legacy only for an invalid Space claim the core refuses); Python judgement in src/office/doc_comments.py deleted, adapter probes in old order staged and extracts typed facts only, space/doc/author/body/quote text never cross IPC, SQLite execution stays in Python, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/office-doc-comments-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/office/doc_comments.py"
      ],
      "wiring_status": "wired default on: office doc-comments judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated study verdict)",
      "jarvis_path": "src/dual_engine/life_study_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/life_study_judgement.py",
        "sidecar/src/life-study-judgement.ts",
        "src/life/study.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 215th batch A (2026-12-23): life study-card verdicts moved to TS sole authority sidecar/src/life-study-judgement.ts (IPC life.study, real Space envelope, global_legacy only for an invalid Space claim the core refuses); Python judgement in src/life/study.py deleted, adapter probes in old order staged and extracts typed facts only, space/deck/front/back text never cross IPC, JSON store execution stays in Python, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/life-study-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/life/study.py"
      ],
      "wiring_status": "wired default on: life study judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated anomaly verdict)",
      "jarvis_path": "src/dual_engine/data_anomaly_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/data_anomaly_judgement.py",
        "sidecar/src/data-anomaly-judgement.ts",
        "src/data_ops/anomaly_rules.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 216th batch A (2026-12-23): data anomaly-rule verdicts moved to TS sole authority sidecar/src/data-anomaly-judgement.ts (IPC data.anomaly, real Space envelope, global_legacy only for an invalid Space claim the core refuses); Python judgement in src/data_ops/anomaly_rules.py deleted, adapter probes in old order staged and extracts typed facts only, space/metric text never cross IPC, JSON cooldown ledger execution stays in Python, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/data-anomaly-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/data_ops/anomaly_rules.py"
      ],
      "wiring_status": "wired default on: data anomaly judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated report verdict)",
      "jarvis_path": "src/dual_engine/data_report_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/data_report_judgement.py",
        "sidecar/src/data-report-judgement.ts",
        "src/data_ops/report_render.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 217th batch A (2026-12-23): data report verdicts moved to TS sole authority sidecar/src/data-report-judgement.ts (IPC data.report, real Space envelope, global_legacy only for an invalid Space claim the core refuses); Python judgement in src/data_ops/report_render.py deleted, adapter probes in old order staged and extracts typed facts only, space/title/column/row text never cross IPC, Markdown/CSV/HTML rendering stays in Python, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/data-report-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/data_ops/report_render.py"
      ],
      "wiring_status": "wired default on: data report judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated topo verdict)",
      "jarvis_path": "src/dual_engine/topo_sort_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/topo_sort_judgement.py",
        "sidecar/src/topo-sort-judgement.ts",
        "src/common/topo_sort.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 218th batch A (2026-12-23): topo sort verdicts moved to TS sole authority sidecar/src/topo-sort-judgement.ts (IPC topo.sort, global_legacy envelope, public API carries no Space); Python judgement in src/common/topo_sort.py deleted, adapter probes in old order staged per phase and extracts typed facts only, node names never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/topo-sort-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/topo_sort.py"
      ],
      "wiring_status": "wired default on: topo sort judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated edge readiness verdict)",
      "jarvis_path": "src/dual_engine/edge_readiness_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/edge_readiness_judgement.py",
        "sidecar/src/edge-readiness-judgement.ts",
        "src/common/edge_readiness.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 219th batch A (2026-12-23): edge readiness verdicts moved to TS sole authority sidecar/src/edge-readiness-judgement.ts (IPC edge.readiness, global_legacy envelope, public API carries no Space); Python judgement in src/common/edge_readiness.py deleted, adapter probes in old order staged per phase and extracts typed facts only, node names never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/edge-readiness-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/edge_readiness.py"
      ],
      "wiring_status": "wired default on: edge readiness judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated collab edit verdict)",
      "jarvis_path": "src/dual_engine/collab_edit_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/collab_edit_judgement.py",
        "sidecar/src/collab-edit-judgement.ts",
        "src/common/collab_edit.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 220th batch A (2026-12-23): collab edit verdicts moved to TS sole authority sidecar/src/collab-edit-judgement.ts (IPC collab.edit, compare global_legacy envelope, presence Space envelope); Python judgement in src/common/collab_edit.py deleted, adapter probes in old order staged per phase and extracts typed facts only, actor/Space names never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/collab-edit-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/collab_edit.py"
      ],
      "wiring_status": "wired default on: collab edit judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated adapter catalog verdict)",
      "jarvis_path": "src/dual_engine/adapter_catalog_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/adapter_catalog_judgement.py",
        "sidecar/src/adapter-catalog-judgement.ts",
        "src/integrations/adapter_contract.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 221st batch A (2026-12-23): adapter catalog verdicts moved to TS sole authority sidecar/src/adapter-catalog-judgement.ts (IPC adapter.catalog, global_legacy envelope); Python judgement in src/integrations/adapter_contract.py deleted, adapter probes in old order staged per phase and extracts typed facts only, display/class/auth/scope/report values never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/adapter-catalog-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/integrations/adapter_contract.py"
      ],
      "wiring_status": "wired default on: adapter catalog judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated team reconcile verdict)",
      "jarvis_path": "src/dual_engine/team_reconcile_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/team_reconcile_judgement.py",
        "sidecar/src/team-reconcile-judgement.ts",
        "src/ai/team_reconcile.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 222nd batch A (2026-12-23): team reconcile verdicts moved to TS sole authority sidecar/src/team-reconcile-judgement.ts (IPC team.reconcile, global_legacy envelope); Python judgement in src/ai/team_reconcile.py deleted, adapter probes in old order staged per phase and extracts typed facts only, task id/title/status/assignee/space/artifact values never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/team-reconcile-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/team_reconcile.py"
      ],
      "wiring_status": "wired default on: team reconcile judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated connections status verdict)",
      "jarvis_path": "src/dual_engine/connections_status_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/connections_status_judgement.py",
        "sidecar/src/connections-status-judgement.ts",
        "src/integrations/connections.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 223rd batch A (2026-12-23): connection-route status verdicts moved to TS sole authority sidecar/src/connections-status-judgement.ts (IPC connections.status, global_legacy envelope); Python judgement in src/integrations/connections.py deleted, adapter probes in old order staged per phase and extracts typed facts only, status values/key names/platform text never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/connections-status-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/integrations/connections.py"
      ],
      "wiring_status": "wired default on: connections status judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated skill library verdict)",
      "jarvis_path": "src/dual_engine/skill_library_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/skill_library_judgement.py",
        "sidecar/src/skill-library-judgement.ts",
        "src/gateway/skill_library.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 226th batch A (2026-12-23): skill library verdicts moved to TS sole authority sidecar/src/skill-library-judgement.ts (IPC skill.library, global_legacy envelope); Python judgement in src/gateway/skill_library.py deleted, adapter probes in old order and extracts typed facts only, skill names/descriptions/authors/categories/capabilities/paths/ids never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/skill-library-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/skill_library.py"
      ],
      "wiring_status": "wired default on: skill library judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated market intel verdict)",
      "jarvis_path": "src/dual_engine/market_intel_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/market_intel_judgement.py",
        "sidecar/src/market-intel-judgement.ts",
        "src/data_ops/market_intel.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 227th batch A (2026-12-23): market intel digest verdicts moved to TS sole authority sidecar/src/market-intel-judgement.ts (IPC data.market_intel, true Space envelope, blank claim global_legacy); Python judgement in src/data_ops/market_intel.py deleted, adapter probes in old order and extracts typed facts only, entry titles/urls/sources/summaries/topic names/keywords/Space text never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/market-intel-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/data_ops/market_intel.py"
      ],
      "wiring_status": "wired default on: market intel judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated graph summary verdict)",
      "jarvis_path": "src/dual_engine/graph_summary_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/graph_summary_judgement.py",
        "sidecar/src/graph-summary-judgement.ts",
        "src/intelligence/graph_summary_memory.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 228th batch A (2026-12-23): graph/summary/memory verdicts moved to TS sole authority sidecar/src/graph-summary-judgement.ts (IPC intel.graph_summary, true Space envelope, invalid claim global_legacy); Python judgement in src/intelligence/graph_summary_memory.py deleted, adapter probes in old order and extracts typed facts only, subjects/predicates/objects/sentence text/source refs/entry ids and text/Space text never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/graph-summary-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/intelligence/graph_summary_memory.py"
      ],
      "wiring_status": "wired default on: graph summary judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated image batch verdict)",
      "jarvis_path": "src/dual_engine/image_batch_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/image_batch_judgement.py",
        "sidecar/src/image-batch-judgement.ts",
        "src/ai/image_batch.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 229th batch A (2026-12-23): batch image conversion verdicts moved to TS sole authority sidecar/src/image-batch-judgement.ts (IPC media.image_batch, true Space envelope, blank claim global_legacy); Python judgement in src/ai/image_batch.py deleted, adapter probes in old order and extracts typed facts only, image bytes/file names/Space text/target-format text/exception text never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/image-batch-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/image_batch.py"
      ],
      "wiring_status": "wired default on: image batch judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated resumable upload verdict)",
      "jarvis_path": "src/dual_engine/resumable_upload_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/resumable_upload_judgement.py",
        "sidecar/src/resumable-upload-judgement.ts",
        "src/common/resumable_upload.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 230th batch A (2026-12-23): resumable upload ledger verdicts moved to TS sole authority sidecar/src/resumable-upload-judgement.ts (IPC upload.resumable, true Space envelope, blank/non-text claim global_legacy); Python judgement in src/common/resumable_upload.py deleted, adapter probes in old order and extracts typed facts only, chunk bytes/file names/session ids/Space text/exception text never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/resumable-upload-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/resumable_upload.py"
      ],
      "wiring_status": "wired default on: resumable upload judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated text table verdict)",
      "jarvis_path": "src/dual_engine/text_table_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/text_table_judgement.py",
        "sidecar/src/text-table-judgement.ts",
        "src/common/text_table.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 231st batch A (2026-12-23): text table verdicts moved to TS sole authority sidecar/src/text-table-judgement.ts (IPC text.table, global_legacy envelope, no Space claimed); Python judgement in src/common/text_table.py deleted, adapter probes in old order and extracts typed facts only, cell/header/record/separator text and exception text never cross IPC, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/text-table-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/text_table.py"
      ],
      "wiring_status": "wired default on: text table judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated feature flag verdict)",
      "jarvis_path": "src/dual_engine/feature_flags_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/feature_flags_judgement.py",
        "sidecar/src/feature-flags-judgement.ts",
        "src/common/feature_flags.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 232nd batch A (2026-12-23): feature flag verdicts moved to TS sole authority sidecar/src/feature-flags-judgement.ts (IPC feature.flags, caller true Space envelope on evaluate, blank/non-text Space and define via global_legacy); Python judgement in src/common/feature_flags.py deleted, adapter probes in old order and extracts typed facts only, flag key/Space/subject/allowlist contents and exception text never cross IPC, core unavailable fails closed. approval_required echoed as a boolean fact and refilled exactly locally; approval authority untouched, a flag never bypasses approval. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/feature-flags-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/feature_flags.py"
      ],
      "wiring_status": "wired default on: feature flags judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated survey analysis verdict)",
      "jarvis_path": "src/dual_engine/survey_analysis_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/survey_analysis_judgement.py",
        "sidecar/src/survey-analysis-judgement.ts",
        "src/data_ops/survey_analysis.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 233rd batch A (2026-12-23): survey analysis verdicts moved to TS sole authority sidecar/src/survey-analysis-judgement.ts (IPC survey.analysis, stripped caller Space envelope, blank Space via global_legacy); Python judgement in src/data_ops/survey_analysis.py deleted, adapter probes in old order and extracts typed facts only, Space/question id/type/option text/answer content/text samples never cross IPC and are refilled locally, email/phone redaction stays Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/survey-analysis-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/data_ops/survey_analysis.py"
      ],
      "wiring_status": "wired default on: survey analysis judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated business card verdict)",
      "jarvis_path": "src/dual_engine/business_card_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/business_card_judgement.py",
        "sidecar/src/business-card-judgement.ts",
        "src/office/business_card.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 234th batch A (2026-12-23): business card verdicts moved to TS sole authority sidecar/src/business-card-judgement.ts (IPC office.business_card, global_legacy envelope); Python judgement in src/office/business_card.py deleted, adapter probes in old order and extracts typed facts only, card text/names/phones/emails/websites/addresses/vCard values never cross IPC and are refilled locally, regex extraction/escaping stays Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/business-card-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/office/business_card.py"
      ],
      "wiring_status": "wired default on: business card judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated email rules verdict)",
      "jarvis_path": "src/dual_engine/email_rules_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/email_rules_judgement.py",
        "sidecar/src/email-rules-judgement.ts",
        "src/ai/email_rules.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 308th batch A (2026-12-25): email rules verdicts (enable switch, mailbox status variant, rule from_dict defaults, rule-file load selection, add-rule id/action/regex gates, match_rule AND-condition verdict, summary status and plan-step variant, seen-id load selection and cap, poll double gate with per-message skip and final counts) moved to the TS core; Python probes typed facts only (candidate-equality booleans, presence/truthiness flags, containment and regex-search booleans, shape codes, counts), sender/subject/body/snippet text, rule names and patterns, message ids and summaries never cross IPC and are refilled locally; substring/regex search/JSON/file IO/Gmail client/plan store/summarizer/uuid stay Python; core unavailable fails closed (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/email-rules-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/email_rules.py"
      ],
      "wiring_status": "wired default on: email rules judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated opinion monitor verdict)",
      "jarvis_path": "src/dual_engine/opinion_monitor_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/opinion_monitor_judgement.py",
        "sidecar/src/opinion-monitor-judgement.ts",
        "src/ai/opinion_monitor.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 307th batch A (2026-12-25): opinion monitor verdicts (Space gate, ledger-corruption classification, watch-rule normalization with empty-keyword gate and name/keyword truncation, rule list/delete/report selection, lexicon sentiment scoring and label banding, keyword-hit aggregation with sentiment counts, surge verdict) moved to the TS core; Python probes typed facts only (stripped lengths, ledger shape codes, per-row match booleans, keyword-match flags with lexicon hit counts, surge numbers), space/rule name/keyword/feed title/summary/link/ledger rows never cross IPC and are refilled locally; lexicon/keyword search/JSON/file IO/locks/uuid stay Python; core unavailable fails closed (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/opinion-monitor-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/opinion_monitor.py"
      ],
      "wiring_status": "wired default on: opinion monitor judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated contract review verdict)",
      "jarvis_path": "src/dual_engine/contract_review_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/contract_review_judgement.py",
        "sidecar/src/contract-review-judgement.ts",
        "src/ai/contract_review.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 306th batch A (2026-12-25): contract review verdicts (too-short text gate, twelve-category CUAD-subset checklist first-matching-needle selection, evidence window offsets, high-risk grading, not-found categories with high-risk count, title truncation length) moved to the TS core; Python probes typed facts only (stripped-text length, per-needle hit offsets with needle lengths, title length), contract text/title text/evidence excerpts never cross IPC and are refilled locally; sha256/needle search stay Python; core unavailable fails closed (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/contract-review-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/contract_review.py"
      ],
      "wiring_status": "wired default on: contract review judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated support draft verdict)",
      "jarvis_path": "src/dual_engine/support_draft_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/support_draft_judgement.py",
        "sidecar/src/support-draft-judgement.ts",
        "src/ai/support_draft.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 305th batch A (2026-12-25): support draft verdicts (Space-required gate, customer-message non-empty gate, model-vs-template draft mode with empty-model gate, truncation lengths with tier/status, ledger corruption classification, list row inclusion, approve/reject/send transition gates and send gate in old order (sender before Space)) moved to the TS core; Python probes typed facts only (stripped-text lengths, presence booleans, status codes, row match booleans, ledger shape codes), space/channel/customer/message/draft text/draft id/status text never crosses IPC and is refilled locally; file IO/uuid/model/sender callables stay Python; core unavailable fails closed (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/support-draft-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/support_draft.py"
      ],
      "wiring_status": "wired default on: support draft judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated simultaneous verdict)",
      "jarvis_path": "src/dual_engine/simultaneous_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/simultaneous_judgement.py",
        "sidecar/src/simultaneous-judgement.ts",
        "src/ai/simultaneous.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 304th batch A (2026-12-25): simultaneous verdicts (translate-engine and target-language init gates in old order, partial display-only verdict, commit gates (empty sentence, segment-bound order), empty-translation gate with spoken verdict, dual-subtitle row inclusion, stats counts/mode) moved to the TS core; Python probes typed facts only (presence booleans, stripped-text lengths, segment-bound comparison outcome, committed/spoken counts), source/translation/target/tier text never crosses IPC and is refilled locally; translate/speak callables and committed ledger stay Python; core unavailable fails closed (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/simultaneous-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/simultaneous.py"
      ],
      "wiring_status": "wired default on: simultaneous judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated social queue verdict)",
      "jarvis_path": "src/dual_engine/social_queue_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/social_queue_judgement.py",
        "sidecar/src/social-queue-judgement.ts",
        "src/ai/social_queue.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 303rd batch A (2026-12-25): social queue verdicts (Space-required gate, platform allowlist and body non-empty gates, scheduled-time ISO/tz gates and 5000-char truncation length, ledger corruption classification, list/due row inclusion, request-publish status gate and cancel transition gate, old check order) moved to the TS core; Python probes typed facts only (stripped-text lengths, platform/status codes, parse/tz booleans, row match booleans, due delta microseconds, ledger shape codes), space/platform/body/draft id/status/scheduled-time text never crosses IPC and is refilled locally; file IO, uuid and clock stay Python; core unavailable fails closed (80000-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/social-queue-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/social_queue.py"
      ],
      "wiring_status": "wired default on: social queue judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated agent cli verdict)",
      "jarvis_path": "src/dual_engine/agent_cli_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/agent_cli_judgement.py",
        "sidecar/src/agent-cli-judgement.ts",
        "src/cli/agent_commands.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 301st batch A (2026-12-25): agent CLI verdicts (list role/status truthiness filtering with total counted before offset/limit pagination slicing, create config truthiness fallback and initial idle status, get/delete/status/metrics/logs existence gates, run/stop unconditional status transitions with run total_tasks increment, metrics/logs unavailable verdicts) moved to the TS sole authority; Python old judgement deleted, probes only (role/status equality booleans, existence and config-truthiness booleans, total_tasks integer, transition kind code), name/role/description/config/id/task/level text never cross IPC, uuid/clock/argparse stay Python, global_legacy envelope with payload claim mismatch refused. Narrowing: bounded plain records with integer total_tasks and bounded integer limit/offset. 80000-case differential parity vs deleted Python, 0 mismatches, plus alt-seed 3000.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/agent-cli-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/cli/agent_commands.py"
      ],
      "wiring_status": "wired default on: agent cli judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated memory cli verdict)",
      "jarvis_path": "src/dual_engine/memory_cli_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/memory_cli_judgement.py",
        "sidecar/src/memory-cli-judgement.ts",
        "src/cli/memory_commands.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 300th batch A (2026-12-25): memory CLI verdicts (add type-enum gate and tags/metadata truthiness fallback, get/delete existence gates, search filtering/match/importance order/limit slicing with total-after-slice quirk, list filtering/created_at order/pagination/80-char truncation, stats counting/average, clear/export selection, import existing-id skipping including in-batch duplicates, type/importance gates, field defaults and partial-import ordering) moved to the TS sole authority; Python old judgement deleted, probes only (enum outcome, equality/substring booleans, importance numbers, created_at ranks, opaque category/id codes), content/tags/category/id text never cross IPC, uuid/clock/argparse/file IO stay Python, global_legacy envelope with payload claim mismatch refused. Narrowing: bounded plain entries with finite importance, string created_at and import dict-of-dict rows. 80000-case differential parity vs deleted Python, 0 mismatches, plus alt-seed 3000.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/memory-cli-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/cli/memory_commands.py"
      ],
      "wiring_status": "wired default on: memory cli judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated path rewrite verdict)",
      "jarvis_path": "src/dual_engine/path_rewrite_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/path_rewrite_judgement.py",
        "sidecar/src/path-rewrite-judgement.ts",
        "src/backup/path_rewrite.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 299th batch A (2026-12-25): backup path rewrite verdicts (old/new root empty gates after separator stripping, raw empty gate, JSON parse-failure no-change, recursive dict-value/list/string traversal, string prefix match exact or slash-normalized case-insensitive with boundary requirement and rewrite counting, sqlite column root gate, non-string row skip, three-probe row attempt gate) moved to the TS sole authority; Python old judgement deleted, probes only (text lengths, JSON parse outcome, node kinds, prefix equality booleans, boundary character class, probe-hit booleans), path/JSON text never cross IPC, sqlite/file IO and JSON codec stay Python, global_legacy envelope with payload claim mismatch refused. Narrowing: bounded plain str roots and sqlite TEXT column JSON text. 80000-case differential parity vs deleted Python, 0 mismatches, plus alt-seed 3000.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/path-rewrite-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/backup/path_rewrite.py"
      ],
      "wiring_status": "wired default on: backup path rewrite judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated skill binding verdict)",
      "jarvis_path": "src/dual_engine/skill_binding_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/skill_binding_judgement.py",
        "sidecar/src/skill-binding-judgement.ts",
        "src/gateway/skill_bindings.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 298th batch A (2026-12-25): skill binding verdicts (list_all dict filtering with stable created_at ordering, employees_for_skill selection with name dedup/sort, skills_for_employee empty gate and row matching with id-exact priority/legacy no-id rows by name plus skill dedup, binding first-match, bind idempotent hit with legacy id backfill decision and employee_id/actor truncation limits, unbind empty gate with all-match removal, remove_skill clearing count, rename_employee gates with casefold hit selection) moved to the TS sole authority; Python old judgement deleted, probes only (str/strip/casefold, equality/truthiness booleans, sort ranks, distinct-value codes, text lengths), employee/skill/actor text never cross IPC, name cleaning/ledger IO/locks/uuid/clocks/identity backfill stay Python, global_legacy envelope with payload claim mismatch refused. Narrowing: gateway bounded plain str inputs and JSON-shaped ledger rows. 80000-case differential parity vs deleted Python, 0 mismatches, plus alt-seed 3000.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/skill-binding-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/skill_bindings.py"
      ],
      "wiring_status": "wired default on: skill binding judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated rss subscription verdict)",
      "jarvis_path": "src/dual_engine/rss_subscription_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/rss_subscription_judgement.py",
        "sidecar/src/rss-subscription-judgement.ts",
        "src/ai/rss_monitor.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 297th batch A (2026-12-25): RSS subscription verdicts (Space-required gate, add name/interval/enabled gates with 80-character name truncation, per-Space 200 cap, id collision, list per-Space selection, find first-match, update field gates with validator clearing on URL change, delete cascade selection) moved to the TS sole authority; Python old judgement deleted, probes only (str/split, equality/truthiness booleans, text lengths, clamped interval value), space/name/url/id text never cross IPC, SSRF literal-address check/feed parsing/ledger IO/locks/clocks/uuid/audit stay Python, Space envelope with payload claim mismatch refused. Narrowing: gateway bounded plain str/int/bool inputs and JSON-shaped ledger rows. 80000-case differential parity vs deleted Python, 0 mismatches, plus alt-seed 3000.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/rss-subscription-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/rss_monitor.py"
      ],
      "wiring_status": "wired default on: rss subscription judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated correction rules verdict)",
      "jarvis_path": "src/dual_engine/correction_rules_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/correction_rules_judgement.py",
        "sidecar/src/correction-rules-judgement.ts",
        "src/ai/correction_rules.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 296th batch A (2026-12-25): correction rules verdicts (scope alias normalisation with bot-name limit, content non-empty/limit gate, source/reason truncation limits, disk-row normalisation, list selection with effective global-first order, get first-match, revoke existence/idempotence/history trimming, rules-block tag selection) moved to the TS sole authority; Python old judgement deleted, probes only (str/strip, equality/truthiness booleans, text lengths), bot/content/source/reason/by/id text never cross IPC, JSON IO/locks/clocks/uuid/audit stay Python, global_legacy envelope with payload claim mismatch refused. Narrowing: gateway/tool bounded plain str inputs and JSON-shaped store rows. 80000-case differential parity vs deleted Python, 0 mismatches, plus alt-seed 3000.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/correction-rules-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/correction_rules.py"
      ],
      "wiring_status": "wired default on: correction rules judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated health remind verdict)",
      "jarvis_path": "src/dual_engine/life_health_remind_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/life_health_remind_judgement.py",
        "sidecar/src/life-health-remind-judgement.ts",
        "src/life/health_remind.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 295th batch A (2026-12-25): life health remind verdicts (space gate, kind whitelist, HH:MM time shape with dedupe/sort, weekday dedupe/sort/range, label gate with truncation limit, day gate with weekday computation, due selection with time ordering, ack existence/dedupe, list/delete Space selection with counts) moved to the TS sole authority; Python old judgement deleted, probes only (str/strip, int conversion, equality/truthiness booleans, time shape components, date components), space/label/id and day/time text never cross IPC, JSON IO/lock/uuid stay Python, real Space envelope with blank Space under global_legacy for the old refusal and payload claim mismatch refused. Narrowing: gateway-bounded plain str/int inputs and well-formed store rows. 80000-case differential parity vs deleted Python, 0 mismatches, plus alt-seed 3000.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/life-health-remind-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/life/health_remind.py"
      ],
      "wiring_status": "wired default on: life health remind judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated supplier compare verdict)",
      "jarvis_path": "src/dual_engine/supplier_compare_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/supplier_compare_judgement.py",
        "sidecar/src/supplier-compare-judgement.ts",
        "src/ai/supplier_compare.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 294th batch A (2026-12-25): supplier compare verdicts (Space/label gates, Decimal amount validation and positivity, moq/lead floors, currency fallback/truncation, supplier truncation, same Space+SKU+supplier overwrite selection, list filtering and sku/supplier ordering, compare qty gate, landed/total quantisation ROUND_HALF_UP, moq eligibility, eligible-first landed/lead ranking and best selection) moved to the TS sole authority; Python old judgement deleted, probes only (str/strip, int conversion, equality tokens, ordering ranks, dict access), Space/sku/supplier text never cross IPC, amount decimal text is a numeric fact, file IO/lock/clocks/uuid stay Python, real Space envelope with blank Space under global_legacy for the old refusal and payload claim mismatch refused. Narrowing: gateway-bounded plain str/int inputs and well-formed store rows. 80000-case differential parity vs deleted Python, 0 mismatches, plus alt-seed 3000.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/supplier-compare-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/supplier_compare.py"
      ],
      "wiring_status": "wired default on: supplier compare judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated intel report verdict)",
      "jarvis_path": "src/dual_engine/intel_report_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/intel_report_judgement.py",
        "sidecar/src/intel-report-judgement.ts",
        "src/intel/report.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 293rd batch A (2026-12-24): intel weekly report rendering verdicts (candidate status counts and label/fallback selection, licence allowed display, advisory ecosystem/package and queried-empty branches, version-change fallback chains, capability-gap relevance filtering and four-state labels, adoptable/rejected partitioning, unfetched three-source de-duplication order, provenance history branches, empty-section branches and report stamp truncation; file writing/clocks retained in Python) moved to TS sole authority (IPC intel.report, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes only, typed facts only in IPC, repo url/name/url/report text refilled locally; 80000-case differential parity vs deleted Python, 0 mismatches.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/intel-report-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/intel/report.py"
      ],
      "wiring_status": "wired default on: intel report judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated model registry verdict)",
      "jarvis_path": "src/dual_engine/model_registry_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/model_registry_judgement.py",
        "sidecar/src/model-registry-judgement.ts",
        "src/model_gateway/model_registry.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 292nd batch A (2026-12-24): model registry query/merge verdicts (get_by_provider/get_by_status index-order presence selection behind list_active/list_deprecated/list_disabled/get_active, find_by_capability capability-name and context-bound filtering, _merge_disk_models disk/memory merge order, deleted exclusion and by_provider/by_status grouping; registration/unregistration/status mutation/persistence IO/clocks retained in Python) moved to TS sole authority (IPC model.registry, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes only, typed facts only in IPC, model id/provider/status/owner text refilled locally; 80000-case differential parity vs deleted Python, 0 mismatches.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/model-registry-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/model_gateway/model_registry.py"
      ],
      "wiring_status": "wired default on: model registry judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated distill retrieval verdict)",
      "jarvis_path": "src/dual_engine/ai_distill_retrieval_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/ai_distill_retrieval_judgement.py",
        "sidecar/src/ai-distill-retrieval-judgement.ts",
        "src/ai/distill.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 291st batch A (2026-12-24): distill category/retrieval/few-shot verdicts (classify_text keyword category order, normalize_category code/label/fallback pick, score_example overlap plus same-category bonus, retrieve_examples category pick/positive filter/ranking/Top-K slice, build_fewshot_block enabled/no-examples/over-limit truncation picks, fewshot_enabled_for default; normalize_level/sanitize_text security surfaces retained in Python) moved to TS sole authority (IPC ai.distill_retrieval, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes only, typed facts only in IPC, question/example/category text refilled locally; 80000-case differential parity vs deleted Python, 0 mismatches.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/ai-distill-retrieval-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/distill.py"
      ],
      "wiring_status": "wired default on: distill retrieval judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated chain-of-thought reasoning verdict)",
      "jarvis_path": "src/dual_engine/reasoning_chain_of_thought_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/reasoning_chain_of_thought_judgement.py",
        "sidecar/src/reasoning-chain-of-thought-judgement.ts",
        "src/ai/reasoning/chain_of_thought.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 290th batch A (2026-12-24): chain-of-thought reasoning verdicts (confidence clamping, strategy/metadata picks, premise membership first-error, correction target gate, finalize default premise filtering and confidence picks with contradiction discount, contradiction severity, type-weighted auto-confidence, steps-by-type selection, trace premise numbering) moved to TS sole authority (IPC reasoning.chain_of_thought, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes only, typed facts only in IPC, content/premise/step-id text refilled locally; 80000-case differential parity vs deleted Python, 0 mismatches.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/reasoning-chain-of-thought-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/reasoning/chain_of_thought.py"
      ],
      "wiring_status": "wired default on: chain-of-thought reasoning judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated deductive reasoning verdict)",
      "jarvis_path": "src/dual_engine/reasoning_deductive_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/reasoning_deductive_judgement.py",
        "sidecar/src/reasoning-deductive-judgement.ts",
        "src/ai/reasoning/deductive.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 289th batch A (2026-12-24): deductive reasoning verdicts (forward-chaining closure known set/rule order/already-known skip/premise-subset firing/firing order/confidence-justification picks, reason provider-generate vs no-provider fallback branch) moved to TS sole authority (IPC reasoning.deductive, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes only, typed facts only in IPC, premise/rule/conclusion/question/context/answer text refilled locally; 80000-case differential parity vs deleted Python, 0 mismatches.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/reasoning-deductive-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/reasoning/deductive.py"
      ],
      "wiring_status": "wired default on: deductive reasoning judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated image format verdict)",
      "jarvis_path": "src/dual_engine/image_format_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/image_format_judgement.py",
        "sidecar/src/image-format-judgement.ts",
        "src/common/image_format.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 288th batch A (2026-12-24): image format verdicts (allowed-formats unknown-name refusal, bytes-like/empty data refusal, Pillow structure/verify failure fail-closed, format/dimension gates, allowed membership gate, media-type/extension/int picks) moved to TS sole authority (IPC media.image_format, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes only, typed facts only in IPC, image bytes/format names/error text refilled locally, bad images return None; 80000-case differential parity vs deleted Python, 0 mismatches.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/image-format-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/image_format.py"
      ],
      "wiring_status": "wired default on: image format judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated desktop firewall verdict)",
      "jarvis_path": "src/dual_engine/desktop_firewall_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/desktop_firewall_judgement.py",
        "sidecar/src/desktop-firewall-judgement.ts",
        "src/desktop/firewall.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 287th batch A (2026-12-24): desktop firewall read-only inspection verdicts (PowerShell run-result pick, JSON list-parse acceptance and dict-item keep selection, allow-rule answer pick, PowerShell truthy and network-category picks, final risk/reason/error/guidance ordering) moved to TS sole authority (IPC desktop.firewall, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes only, typed facts only in IPC, names/addresses/ports/error text refilled locally, never auto-modifies firewall; 80000-case differential parity vs deleted Python, 0 mismatches.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/desktop-firewall-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/desktop/firewall.py"
      ],
      "wiring_status": "wired default on: desktop firewall judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated audio metadata verdict)",
      "jarvis_path": "src/dual_engine/desktop_about_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/desktop_about_judgement.py",
        "sidecar/src/desktop-about-judgement.ts",
        "src/desktop/about.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 286th batch A (2026-12-24): desktop about-page verdicts (package version source, git cache gate/parse, build-info acceptance, build-time fallback chain, stamped identity and final picks) moved to TS sole authority (IPC desktop.about, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes only, typed facts only in IPC, error text refilled locally; 80000-case differential parity vs deleted Python, 0 mismatches.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/desktop-about-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/desktop/about.py"
      ],
      "wiring_status": "wired default on: desktop about judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated audio metadata verdict)",
      "jarvis_path": "src/dual_engine/audio_metadata_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/audio_metadata_judgement.py",
        "sidecar/src/audio-metadata-judgement.ts",
        "src/music/metadata.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 285th batch A (2026-12-24): music audio-metadata verdicts (extension dispatch/missing/unsupported refusal, WAV error mapping/duration, MP3 ID3v2 tag/frame walk and text decoding) moved to TS sole authority (IPC music.metadata, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes only, typed facts only in IPC, error text refilled locally; 80000-case differential parity vs deleted Python, 0 mismatches.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/audio-metadata-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/music/metadata.py"
      ],
      "wiring_status": "wired default on: audio metadata judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated midi verdict)",
      "jarvis_path": "src/dual_engine/midi_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/midi_judgement.py",
        "sidecar/src/midi-judgement.ts",
        "src/music/midi.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 284th batch A (2026-12-24): music MIDI SMF verdicts (header/track acceptance, VLQ/running-status event walking, note pairing, tempo-map duration, transpose range with drum exemption, pitch statistics) moved to TS sole authority (IPC music.midi, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes only, typed facts only in IPC, error text refilled locally; 80000-case differential parity vs deleted Python, 0 mismatches.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/midi-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/music/midi.py"
      ],
      "wiring_status": "wired default on: midi judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated ingest job verdict)",
      "jarvis_path": "src/dual_engine/ingest_job_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/ingest_job_judgement.py",
        "sidecar/src/ingest-job-judgement.ts",
        "src/knowledge/ingest_jobs.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 283rd batch A (2026-12-24): knowledge ingest job verdicts (error-code branch, known-vs-fallback message choice, progress percent, queue limit) moved to TS sole authority (IPC ops.ingest_job, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes in old order, typed facts only in IPC, exception/code/message/env text refilled locally; 80000-case differential parity vs deleted Python, 0 mismatches.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/ingest-job-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/knowledge/ingest_jobs.py"
      ],
      "wiring_status": "wired default on: ingest job judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated event json safe verdict)",
      "jarvis_path": "src/dual_engine/event_json_safe_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/event_json_safe_judgement.py",
        "sidecar/src/event-json-safe-judgement.ts",
        "src/gateway/events.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 282nd batch A (2026-12-24): gateway event json-safe/summary verdicts (representation branch, summary-text branch) moved to TS sole authority (IPC ops.event_json_safe, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes in old order (is-None, scalar/datetime/dict/seq isinstance, json.dumps attempt; summary dict/str truthiness) and extracts typed facts only, event payload/keys/values never cross IPC, core unavailable fails closed. Validator judgement form only, no verbatim copy.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/event-json-safe-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/events.py"
      ],
      "wiring_status": "wired default on: event json safe judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated signal coalesce verdict)",
      "jarvis_path": "src/dual_engine/signal_coalesce_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/signal_coalesce_judgement.py",
        "sidecar/src/signal-coalesce-judgement.ts",
        "src/gateway/events.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 281st batch A (2026-12-24): gateway signal kind/coalesce verdicts (prefix first-hit kind, first-segment fallback, consecutive same kind+space merge vs append) moved to TS sole authority (IPC ops.signal_coalesce, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes in old order (str/or, prefix startswith, split/strip/all, kind/space equality) and extracts typed facts only, event type/head/space id/seq never cross IPC, core unavailable fails closed. Validator judgement form only, no verbatim copy.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/signal-coalesce-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/events.py"
      ],
      "wiring_status": "wired default on: signal coalesce judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated kernels registry lookup verdict)",
      "jarvis_path": "src/dual_engine/kernels_registry_lookup_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/kernels_registry_lookup_judgement.py",
        "sidecar/src/kernels-registry-lookup-judgement.ts",
        "src/kernels/_registry.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 280th batch A (2026-12-24): kernel registry lookup verdicts (get_entry found vs missing, _read_private present vs absent) moved to TS sole authority (IPC ops.kernels_registry_lookup, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes in old order (dict hash/eq, getattr) and extracts typed facts only, kernel name/entry/private value never cross IPC, core unavailable fails closed. Validator judgement form only, no verbatim copy.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/kernels-registry-lookup-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/kernels/_registry.py"
      ],
      "wiring_status": "wired default on: kernels registry lookup judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated kernels init/shutdown verdict)",
      "jarvis_path": "src/dual_engine/kernels_init_shutdown_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/kernels_init_shutdown_judgement.py",
        "sidecar/src/kernels-init-shutdown-judgement.ts",
        "src/kernels/_base.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 279th batch A (2026-12-24): kernel base initialize/shutdown transition verdicts (target state per action, unconditional from any prior state) moved to TS sole authority (IPC ops.kernels_init_shutdown, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter extracts typed facts only and never reads lifecycle, lifecycle value never crosses IPC, core unavailable fails closed. Validator judgement form only, no verbatim copy.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/kernels-init-shutdown-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/kernels/_base.py"
      ],
      "wiring_status": "wired default on: kernels init/shutdown judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated kernels transition verdict)",
      "jarvis_path": "src/dual_engine/kernels_transition_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/kernels_transition_judgement.py",
        "sidecar/src/kernels-transition-judgement.ts",
        "src/kernels/_base.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 278th batch A (2026-12-24): kernel base pause/resume transition verdicts (pause legal only from READY/UNINITIALIZED, resume legal only from PAUSED, target state per action) moved to TS sole authority (IPC ops.kernels_transition, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes lifecycle in old order with typed facts only, lifecycle value and error text never cross IPC, core unavailable fails closed. Validator judgement form only, no verbatim copy.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/kernels-transition-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/kernels/_base.py"
      ],
      "wiring_status": "wired default on: kernels transition judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated kernels drive-all verdict)",
      "jarvis_path": "src/dual_engine/kernels_drive_all_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/kernels_drive_all_judgement.py",
        "sidecar/src/kernels-drive-all-judgement.ts",
        "src/kernels/_registry.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 277th batch A (2026-12-24): kernel registry drive-all verdicts (absent bucket selection, drive outcome bucket, result key per action) moved to TS sole authority (IPC ops.kernels_drive_all, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes registry entries in old phased order with typed facts only, kernel name, reason text and exception text never cross IPC, core unavailable fails closed. Validator judgement form only, no verbatim copy.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/kernels-drive-all-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/kernels/_registry.py"
      ],
      "wiring_status": "wired default on: kernels drive-all judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated kernels snapshot verdict)",
      "jarvis_path": "src/dual_engine/kernels_snapshot_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/kernels_snapshot_judgement.py",
        "sidecar/src/kernels-snapshot-judgement.ts",
        "src/kernels/_registry.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 276th batch A (2026-12-24): kernel registry snapshot/gap verdicts (has_instance, lifecycle normalisation source, absent reason selection, uninitialized gap inclusion) moved to TS sole authority (IPC ops.kernels_snapshot, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes registry entries in old phased order with typed facts only, kernel name, class name, reason text, lifecycle value and exception text never cross IPC, core unavailable fails closed. Validator judgement form only, no verbatim copy.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/kernels-snapshot-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/kernels/_registry.py"
      ],
      "wiring_status": "wired default on: kernels snapshot judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed before any action, call raises, no fabricated kernels lifecycle verdict)",
      "jarvis_path": "src/dual_engine/kernels_lifecycle_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/kernels_lifecycle_judgement.py",
        "sidecar/src/kernels-lifecycle-judgement.ts",
        "src/gateway/kernels.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 275th batch A (2026-12-24): kernels pause/resume drive verdicts (unknown 404, factory-only 409, no instance 409 with per-action reason selection, illegal state transition 409, success done-key selection) moved to TS sole authority (IPC ops.kernels_lifecycle, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes the kernel registry in old phased order with typed facts only, kernel name, reason text, lifecycle value and exception text never cross IPC, core unavailable fails closed before any action. Validator judgement form only, no verbatim copy.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/kernels-lifecycle-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/kernels.py"
      ],
      "wiring_status": "wired default on: kernels lifecycle judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated alerts list verdict)",
      "jarvis_path": "src/dual_engine/alerts_list_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/alerts_list_judgement.py",
        "sidecar/src/alerts-list-judgement.ts",
        "src/gateway/observability.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 274th batch A (2026-12-24): alerts list verdicts (recent-50 fired_at descending stable selection with falsy fired_at as zero, alert/firing counts, status label and user message; rules count, per-rule enabled status label, severity label selection with unknown/empty fallback and user-message suffix) moved to TS sole authority (IPC ops.alerts_list, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes the AlertStore and rule attributes in old order with typed facts only, alert/rule content, names, descriptions and exception text never cross IPC, core unavailable fails closed. Validator judgement form only, no verbatim copy.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/alerts-list-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/observability.py"
      ],
      "wiring_status": "wired default on: alerts list judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated owner summary verdict)",
      "jarvis_path": "src/dual_engine/owner_summary_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/owner_summary_judgement.py",
        "sidecar/src/owner-summary-judgement.ts",
        "src/gateway/owner_summary.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 273rd batch A (2026-12-24): owner summary verdicts (five-count key/source order, completed-window arithmetic generated_at minus 86400 seconds, per-source success/failure verdict with null count and fixed retry error never zero, overall availability verdict) moved to TS sole authority (IPC ops.owner_summary, global_legacy envelope, payload Space claim refused); Python judgement deleted, adapter probes the five sources in old order with typed facts only, viewer, principal, owners, visible Space ids and exception text never cross IPC, core unavailable fails closed. Validator judgement form only, no verbatim copy.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/owner-summary-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/owner_summary.py"
      ],
      "wiring_status": "wired default on: owner summary judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated competitor watch verdict)",
      "jarvis_path": "src/dual_engine/competitor_watch_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/competitor_watch_judgement.py",
        "sidecar/src/competitor-watch-judgement.ts",
        "src/data_ops/competitor_watch.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 272nd batch A (2026-12-24): competitor watch verdicts (Space gate, watch-name gate with silent 120-char take, watch-URL gates in legacy order public-https/no-credentials/no-localhost-or-.local/no-non-global-IP/no-e-commerce-suffix, per-Space cap, cross-Space-neutral find, snapshot size cap, first/changed with added/removed selection capped at 50 and stored lines capped at 2000, own-Space list selection with has_snapshot) moved to TS sole authority (IPC data.competitor_watch, real Space envelope, global_legacy only for invalid Space claim or the Space-free URL gate); Python judgement deleted, adapter probes in old order with typed facts only, space, name, URL, snapshot text, lines, hashes and exception text never cross IPC, core unavailable fails closed. Validator judgement form only, no verbatim copy.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/competitor-watch-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/data_ops/competitor_watch.py"
      ],
      "wiring_status": "wired default on: competitor watch judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated invoice fields verdict)",
      "jarvis_path": "src/dual_engine/invoice_fields_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/invoice_fields_judgement.py",
        "sidecar/src/invoice-fields-judgement.ts",
        "src/office/invoice_fields.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 271st batch A (2026-12-24): labelled-field acceptance with buyer/seller name truncation at a swallowed tax-id label, tax-id format gates, money-field acceptance, tax-rate acceptance, subtotal+tax vs total and tax-rate consistency warnings in legacy order, missing invoice-number warning, needs_review always true and auto_booked always false moved to TS sole authority (IPC office.invoice_fields, global_legacy envelope); Python judgement deleted, adapter probes in old order with typed facts only, invoice text, names, tax ids, amounts, rates and exception text never cross IPC, core unavailable fails closed. Validator judgement form only, no verbatim copy.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/invoice-fields-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/office/invoice_fields.py"
      ],
      "wiring_status": "wired default on: invoice fields judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated intel recommend-intent verdict)",
      "jarvis_path": "src/dual_engine/intel_recommend_intent_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/intel_recommend_intent_judgement.py",
        "sidecar/src/intel-recommend-intent-judgement.ts",
        "src/intelligence/recommend_intent.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 270th batch A (2026-12-24): rule_recommend reason selection, ranking order and cold-start flags (model_used always False), intent_gate keyword intent selection with high-risk/approval flags (permission_granted always False), emotion_triage priority bands and queue order (auto_replied always False, owner profiling refused), multimodal_manifest modality/engine-status acceptance, understood flags and completeness (fabricated always False) moved to TS sole authority sidecar/src/intel-recommend-intent-judgement.ts (IPC intel.recommend_intent, real Space envelope with global_legacy for invalid claims); Python judgement in src/intelligence/recommend_intent.py deleted, adapter probes in old order and extracts typed facts only (outcome enums, numeric values, comparison/truthiness booleans, probe error stages, codepoints, indices), space/item/message text, tags, refs and exception text never cross IPC and are refilled locally, _common coercions, lower-casing, arithmetic and equality comparison probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/intel-recommend-intent-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/intelligence/recommend_intent.py"
      ],
      "wiring_status": "wired default on: intel recommend-intent judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated intel evaluate-plan verdict)",
      "jarvis_path": "src/dual_engine/intel_evaluate_plan_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/intel_evaluate_plan_judgement.py",
        "sidecar/src/intel-evaluate-plan-judgement.ts",
        "src/intelligence/evaluate_plan.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 269th batch A (2026-12-24): eval_verdict deterministic-check verdict and failed-check selection (judge score signal only), plan_validate sensitive-step/unknown-dependency/resource-over-cap/dependency-cycle problems in legacy order, topological order and valid flag (executed always False), clarification_policy action selection, conflict_scan sorted conflict groups and newest-source suggestion (auto_resolved always False) moved to TS sole authority sidecar/src/intel-evaluate-plan-judgement.ts (IPC intel.evaluate_plan, real Space envelope with global_legacy for invalid claims); Python judgement in src/intelligence/evaluate_plan.py deleted, adapter probes in old order and extracts typed facts only (outcome enums, numeric values, comparison/truthiness booleans, probe error stages, codepoints, indices), space/check/step/record text, resource names and exception text never cross IPC and are refilled locally, _common coercions, repr/grouping, arithmetic and equality/ordering comparison probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/intel-evaluate-plan-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/intelligence/evaluate_plan.py"
      ],
      "wiring_status": "wired default on: intel evaluate-plan judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated phishing verdict)",
      "jarvis_path": "src/dual_engine/phishing_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/phishing_judgement.py",
        "sidecar/src/phishing-judgement.ts",
        "src/security/phishing.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 268th batch A (2026-12-24): phishing verdicts (assess_url fail-closed early blocks, userinfo/IP/punycode/shortener/plain-http/deep-subdomain scoring, brand lookalike/typosquat scoring with first-hit break, credential query parameter scoring, known-domain weak-signal cap, score cap and verdict thresholds, and assess_text empty allow, max URL score, urgency/credential language combination and sender/link domain mismatch) moved to TS sole authority sidecar/src/phishing-judgement.ts (IPC security.phishing, global_legacy envelope, no Space claimed); Python judgement in src/security/phishing.py deleted, adapter probes in old order and extracts typed facts only (outcome booleans, scheme kind, label count, per-brand official/contains booleans, brand length and minimum edit distance, sender equality booleans), URL/text/host/brand text and credential values never cross IPC and are refilled locally, urlparse/parse_qsl, ipaddress parsing, URL regex extraction, substring language matching, registrable-domain derivation, edit-distance values and equality/truthiness comparison probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/phishing-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/security/phishing.py"
      ],
      "wiring_status": "wired default on: phishing judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated context-budget verdict)",
      "jarvis_path": "src/dual_engine/context_budget_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/context_budget_judgement.py",
        "sidecar/src/context-budget-judgement.ts",
        "src/ai/context_budget.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 267th batch A (2026-12-24): context-budget verdicts (resolve_context_window env/config/known/default precedence with invalid-env fallback warning, deterministic_summary key-fact/dialogue-point layering dedupe and character budget, trim_history turn grouping, budget filling, minimum-turn forced fitting, summary merge/truncation and ContextBudgetExceeded verdict) moved to TS sole authority sidecar/src/context-budget-judgement.ts (IPC context.budget, global_legacy envelope, no Space claimed); Python judgement in src/ai/context_budget.py deleted, adapter probes in old order and extracts typed facts only (outcome enums, numeric values, comparison/truthiness booleans, probe error stages, indices, lengths), system/current/history/summary text, provider/model text and exception text never cross IPC and are refilled locally, estimate_tokens counting, env reading/parsing, sentence splitting, key-fact regex matching and equality/truthiness comparison probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/context-budget-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/context_budget.py"
      ],
      "wiring_status": "wired default on: context-budget judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated intel-decision verdict)",
      "jarvis_path": "src/dual_engine/intel_decision_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/intel_decision_judgement.py",
        "sidecar/src/intel-decision-judgement.ts",
        "src/intelligence/decision.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 266th batch A (2026-12-24): intel-decision verdicts (forecast_decision_gate sample/confidence/basis reasons and sensitive-action flag, score_options explicit-weight MCDA scoring and ranking, risk_signals threshold direction and sample probability notes, opportunity_cards dedupe outcome/staleness/relevance order, approval_required always True, executed/contacted_anyone always False) moved to TS sole authority sidecar/src/intel-decision-judgement.ts (IPC intel.decision, real Space envelope with global_legacy for invalid claims); Python judgement in src/intelligence/decision.py deleted, adapter probes in old order and extracts typed facts only (outcome enums, numeric values, comparison/truthiness booleans, probe error stages, codepoints, indices), space/action/option id/criterion/signal name/title/source text and exception text never cross IPC and are refilled locally, _common coercion/datetime parsing and arithmetic/equality and ordering comparison probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/intel-decision-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/intelligence/decision.py"
      ],
      "wiring_status": "wired default on: intel-decision judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads None or caller safe default, fail closed, no fabricated duration verdict)",
      "jarvis_path": "src/dual_engine/duration_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/duration_value_judgement.py",
        "sidecar/src/duration-value-judgement.ts",
        "src/common/duration_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 327th batch A (2026-12-26): duration value verdicts (bounded, or-default, clamped, bool/None/malformed refused, NaN/Inf never silently pick an endpoint) moved to TS sole authority sidecar/src/duration-value-judgement.ts (IPC duration.value); Python adapter probes value kind plus float() repr strings only, core unavailable reads None or caller safe default fail closed; former Python judgement deleted.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/duration-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/duration_value.py"
      ],
      "wiring_status": "wired default on: ratio value judgement (ops-console/personal-context/kernel-tools/providers-metrics/cost-tracker/a2b/evaluation/identity/voiceprint/advanced-config production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads shipped/caller default or None, fail closed, no fabricated timbre verdict)",
      "jarvis_path": "src/dual_engine/timbre_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/timbre_value_judgement.py",
        "sidecar/src/timbre-value-judgement.ts",
        "src/common/timbre_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 333rd batch A (2026-12-26): timbre value verdicts (known cloud TTS voice requested>configured>shipped default alloy, local voice name present only when non-blank string, MIDI program strict int [0,127]) moved to TS sole authority (IPC timbre.value, global_legacy envelope, payload Space claim refused); Python judgement and voice table deleted, adapter probes only (sha256 of stripped name, kind, strict-int string), originals never cross IPC; 907-case differential parity vs deleted Python, 0 mismatches.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/timbre-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/timbre_value.py"
      ],
      "wiring_status": "wired default on: timbre value judgement (voice providers cloud/local voice selection production caller)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads caller default, fail closed, no fabricated rate verdict)",
      "jarvis_path": "src/dual_engine/rate_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/rate_value_judgement.py",
        "sidecar/src/rate-value-judgement.ts",
        "src/common/rate_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 334th batch A (2026-12-26): rate value verdicts (rate window finite in [low,high] else caller default, sample rate finite integer band [1000,384000] else shipped default) moved to TS sole authority (IPC rate.value, global_legacy envelope, payload Space claim refused); Python window/sample judgement deleted, adapter probes only (kind plus float repr strings), originals never cross IPC; 1258-case differential parity vs deleted Python, 0 mismatches.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/rate-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/rate_value.py"
      ],
      "wiring_status": "wired default on: rate value judgement (computer guard rate window, voice sample-rate production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads default timeout/UNKNOWN/unconfirmed/undeduped, fail closed, no fabricated delivery verdict)",
      "jarvis_path": "src/dual_engine/delivery_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/delivery_value_judgement.py",
        "sidecar/src/delivery-value-judgement.ts",
        "src/common/delivery_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 335th batch A (2026-12-26): delivery value verdicts (channel timeout finite in (0,60] clamped else caller default, severity canonical name else UNKNOWN, provider receipt non-empty sid + non-failed status, channel dedupe first-occurrence order over sha256 hashes) moved to TS sole authority (IPC delivery.value, global_legacy envelope, payload Space claim refused); Python verdicts deleted, adapter probes only (kind plus float repr strings, capped labels, hashes), originals never cross IPC; title/body shaping and secret extraction stay local; 1621-case differential parity vs deleted Python, 0 mismatches.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/delivery-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/delivery_value.py"
      ],
      "wiring_status": "wired default on: delivery value judgement (observability alert notify channels, WhatsApp Business production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads None, fail closed, no fabricated price verdict)",
      "jarvis_path": "src/dual_engine/price_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/price_value_judgement.py",
        "sidecar/src/price-value-judgement.ts",
        "src/common/price_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 338th batch A (2026-12-26): price value verdicts (token price strict numeric finite >=0 bool/string/garbage unknown never 0/NaN, model price per-1m normalisation per-1m wins over per-1k never summed, present invalid key kills whole price, legacy per_1k/cost_per_1k first present wins) moved to TS sole authority; Python probes typed facts only (kind plus float repr), provider names never cross IPC (flat-price table lookup stays local); 2256-case differential 0 mismatches (legacy 10**400 token price OverflowError crash now reads None)",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/price-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/price_value.py"
      ],
      "wiring_status": "wired default on: price value judgement (distill channel price + model hub pricing production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads None/defaults, fail safe, no fabricated speech verdict)",
      "jarvis_path": "src/dual_engine/speech_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/speech_value_judgement.py",
        "sidecar/src/speech-value-judgement.ts",
        "src/common/speech_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 339th batch A (2026-12-26): speech value verdicts (transcript segment bounds finite 0<=start<=end, recording chunk seconds [0.01,10] else 0.1 default, voice setting ms to seconds junk reads default finite clamps to validated range, diarization speaker count -1 auto or strict int 1..64; bool/NaN/Inf/junk never pass) moved to TS sole authority; Python probes typed facts only (kind plus float/int repr), no transcript text, audio or settings payload crosses IPC; core unavailable bounds/speakers None, chunk/setting shipped defaults, fail safe; 31458-case differential vs legacy logic, 0 mismatches; former Python verdicts deleted",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/speech-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/speech_value.py"
      ],
      "wiring_status": "wired default on: speech value judgement (simultaneous segment bounds, diarization speaker count, voice session chunk/settings production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable write faces raise and stored extras read zero, fail closed, no fabricated budget verdict, never read unlimited)",
      "jarvis_path": "src/dual_engine/budget_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/budget_value_judgement.py",
        "sidecar/src/budget-value-judgement.ts",
        "src/common/budget_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 341st batch A (2026-12-26): budget numeric verdicts (optional count limit None/empty unlimited else strict integer 0..maximum, optional cost limit finite 0..1e9 round-half-even 6dp, warn ratio strictly inside (0,1), release grant strict numbers cost/calls/tokens/hours capped and must grant something, stored release extra sums capped per row and in total; bool/NaN/Inf/huge/junk never pass and never read unlimited) moved to TS sole authority; Python probes typed facts only (kind plus int/float repr), policy text never crosses IPC, period/task-id/reason text shapes stay local; core unavailable write faces raise and stored extras zero, fail closed; 2209-case differential vs legacy logic, 0 mismatches; former Python numeric verdicts deleted",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/budget-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/budget_value.py"
      ],
      "wiring_status": "wired default on: budget value judgement (src/ai/budget.py employee/task spend gates production caller)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads None, fail closed, no fabricated cost verdict, never read within budget or free)",
      "jarvis_path": "src/dual_engine/cost_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/cost_value_judgement.py",
        "sidecar/src/cost-value-judgement.ts",
        "src/common/cost_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 342nd batch A (2026-12-26): cost numeric verdicts (token count strict true int 0..1e12, timestamp finite epoch [0,4102444800], accumulated total finite >=0; bool/NaN/Inf/huge/junk never pass and never read within budget or free) moved to TS sole authority; Python probes typed facts only (kind plus int/float repr), label/period/provider text never crosses IPC and stays local, max_cost stays money.amount; core unavailable reads None, fail closed; 6408-case differential vs legacy logic, 0 mismatches; former Python numeric verdicts deleted",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/cost-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/cost_value.py"
      ],
      "wiring_status": "wired default on: cost value judgement (twin CostManagers src/cost + src/sre/cost production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable positive/lock/payload refuse, count/estimate read 0, clean-zero reads False, fail closed, no fabricated checkpoint verdict)",
      "jarvis_path": "src/dual_engine/checkpoint_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/checkpoint_value_judgement.py",
        "sidecar/src/checkpoint-value-judgement.ts",
        "src/common/checkpoint_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 345th batch A (2026-12-26): checkpoint numeric verdicts (positive_int true int 1..high, count true int 0..1e9 else 0, count_clean_zero None or true 0 only, lock_timeout finite 0..604800 seconds, estimate count*rate/1e6 with garbage rate 0, payload version/completed/output numbers; bool/NaN/Inf/huge/junk never pass) moved to TS sole authority; Python probes typed facts only (kind plus int/float repr), item/scope/status text never crosses IPC and stays local; core unavailable positive/lock/payload refuse, count/estimate 0, clean-zero False, fail closed; 5337-case differential vs legacy logic, 0 mismatches; former Python numeric verdicts deleted",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/checkpoint-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/checkpoint_value.py"
      ],
      "wiring_status": "wired default on: checkpoint value judgement (reliability checkpointer, tasks checkpoint production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable cache legs read 0,0, days refuse, stored reads 0, estimated reads False, fail closed, no fabricated usage verdict)",
      "jarvis_path": "src/dual_engine/usage_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/usage_value_judgement.py",
        "sidecar/src/usage-value-judgement.ts",
        "src/common/usage_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 346th batch A (2026-12-26): usage numeric verdicts (cache_within_input cache read+write legs clamped to total input, usage_days integral window 0..36500 with huge clamp and negative/garbage refuse, stored_tokens cleaned 0..1e12 garbage 0, stored_estimated only true True/int 1; bool/NaN/Inf/huge/junk never pass) moved to TS sole authority; Python probes typed facts only (kind plus int/float repr and string codepoints), label/id-set/text shape never crosses IPC and stays local; core unavailable cache legs 0,0, days refuse, stored 0, estimated False, fail closed; 4729-case differential vs legacy logic, 0 mismatches; former Python numeric verdicts deleted",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/usage-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/usage_value.py"
      ],
      "wiring_status": "wired default on: usage value judgement (usage meter, account usage ledger production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable port reads None, timeout reads caller default, fail closed, no fabricated remote verdict)",
      "jarvis_path": "src/dual_engine/remote_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/remote_value_judgement.py",
        "sidecar/src/remote-value-judgement.ts",
        "src/common/remote_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 344th batch A (2026-12-26): remote numeric verdicts (listen_port true int or pure digit string 1..65535, probe_timeout finite >0 clamped 0.1..30 seconds; bool/NaN/Inf/huge/junk never pass) moved to TS sole authority; Python probes typed facts only (kind plus int/float repr, string codepoints), mode/IP/host text never crosses IPC and stays local; core unavailable port reads None, timeout reads caller default, fail closed; 4303-case differential vs legacy logic, 0 mismatches; former Python numeric verdicts deleted",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/remote-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/remote_value.py"
      ],
      "wiring_status": "wired default on: remote value judgement (gateway remote_access, gateway main production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable write faces refuse, count reads 0, moment reads None, fail closed, no fabricated circuit verdict)",
      "jarvis_path": "src/dual_engine/circuit_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/circuit_value_judgement.py",
        "sidecar/src/circuit-value-judgement.ts",
        "src/common/circuit_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 343rd batch A (2026-12-26): circuit numeric verdicts (threshold strict true int 1..1000, reset_timeout finite (0,86400] seconds, count read-clean garbage reads 0 capped 1e12, restore_count strict int 0..1e12, epoch/moment finite >=0; bool/NaN/Inf/huge/junk never pass) moved to TS sole authority; Python probes typed facts only (kind plus int/float repr), name text, exception types and callables never cross IPC and stay local; core unavailable write faces refuse, count reads 0, moment reads None, fail closed; 5610-case differential vs legacy logic, 0 mismatches; former Python numeric verdicts deleted",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/circuit-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/circuit_value.py"
      ],
      "wiring_status": "wired default on: circuit value judgement (circuit_breaking, resilience circuit breaker, model_gateway router production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads defaults/zero/None, fail safe, no fabricated voice verdict)",
      "jarvis_path": "src/dual_engine/voice_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/voice_value_judgement.py",
        "sidecar/src/voice-value-judgement.ts",
        "src/common/voice_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 340th batch A (2026-12-26): voice value verdicts (session latency budget digit-string env contract or strict positive int within 600000 else default, transcribe budget env override else 2000+250/audio-second capped, cloud TTS spend finite non-negative round-half-even 6dp junk/negative reads zero, TTS char count finite non-negative truncated capped, turn timing finite 0..3600000 else absent; bool/NaN/Inf/junk never pass) moved to TS sole authority; Python probes typed facts only (kind plus float repr), ledger/env text never crosses IPC; core unavailable budget default/transcribe base/spend+chars zero/timing absent, fail safe; 5608-case differential vs legacy logic, 0 mismatches (legacy superscript digit-string budget ValueError crash now reads default); former Python verdicts deleted",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/voice-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/voice_value.py"
      ],
      "wiring_status": "wired default on: voice value judgement (voice session budgets, TTS providers spend/chars, voice turns timing production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads epoch 0/status None/not delivered, fail closed, no fabricated callback verdict)",
      "jarvis_path": "src/dual_engine/callback_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/callback_value_judgement.py",
        "sidecar/src/callback-value-judgement.ts",
        "src/common/callback_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 337th batch A (2026-12-26): callback value verdicts (platform epoch finite 0..2100-01-01 bool never epoch garbage reads 0, HTTP status true integers 100..599, delivered only 2xx) moved to TS sole authority; Python probes typed facts only (kind plus float repr/integer string), ids/labels/text/approval id/Telegram secret/webhook URL never cross IPC; 2459-case differential 0 mismatches (legacy 10**400 epoch OverflowError crash now reads 0)",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/callback-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/callback_value.py"
      ],
      "wiring_status": "wired default on: callback value judgement (inbound webhook normalisation + outbound delivery store production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads None, fail closed, no fabricated warning verdict)",
      "jarvis_path": "src/dual_engine/warning_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/warning_value_judgement.py",
        "sidecar/src/warning-value-judgement.ts",
        "src/common/warning_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 336th batch A (2026-12-26): warning value verdicts (alert severity/state/type enum strip+casefold unknown never known tier, epoch finite non-negative bool never epoch, finite threshold bool legacy float reading strings never count, evaluation count true integer in bounds) moved to TS sole authority (IPC warning.value, global_legacy envelope, payload Space claim refused); Python verdicts deleted, adapter probes only (kind plus float repr/integer strings, capped enum labels), alert text/ids/labels/tags never cross IPC, text shaping stays local; 6887-case differential parity vs deleted Python, 0 mismatches (huge-int float overflow crash now reads None).",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/warning-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/warning_value.py"
      ],
      "wiring_status": "wired default on: warning value judgement (observability alert models/store production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads None, fail closed, no fabricated pitch verdict)",
      "jarvis_path": "src/dual_engine/pitch_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/pitch_value_judgement.py",
        "sidecar/src/pitch-value-judgement.ts",
        "src/common/pitch_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 332nd batch A (2026-12-26): pitch value verdicts (MIDI pitch strict int [0,127], semitones strict int [-127,127], transposed pitch refuses out of range, never clamp/wrap) moved to TS sole authority sidecar/src/pitch-value-judgement.ts (IPC pitch.value); Python adapter probes kind plus strict-int string only (originals never cross IPC), core unavailable reads None fail closed; former Python judgement deleted.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/pitch-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/pitch_value.py"
      ],
      "wiring_status": "wired default on: pitch value judgement (gateway biz_api semitones production caller)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads caller safe default/silence, fail closed, no fabricated volume verdict)",
      "jarvis_path": "src/dual_engine/volume_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/volume_value_judgement.py",
        "sidecar/src/volume-value-judgement.ts",
        "src/common/volume_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 331st batch A (2026-12-26): volume value verdicts (amplitude clamped [-1,1], volume finite in [low,high] with explicit mute kept, RMS corrupt chunk reads silence with max-abs scaling) moved to TS sole authority sidecar/src/volume-value-judgement.ts (IPC volume.value); Python adapter probes kind plus float() repr facts only (originals never cross IPC), core unavailable reads caller safe default/silence fail closed; former Python judgement deleted.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/volume-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/volume_value.py"
      ],
      "wiring_status": "wired default on: volume value judgement (voice/vad, voice/voiceprint, voice/wake rms_volume production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads caller default, fail closed, no fabricated bool verdict)",
      "jarvis_path": "src/dual_engine/bool_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/bool_value_judgement.py",
        "sidecar/src/bool-value-judgement.ts",
        "src/common/bool_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 330th batch A (2026-12-26): bool value verdicts (real bool, int/float 0/1, true/false word spellings; invalid/missing reads caller default) moved to TS sole authority sidecar/src/bool-value-judgement.ts (IPC bool.value); Python adapter probes kind plus typed facts only (real bool, float() repr for numbers, sha256 of strip+casefold word for strings; originals never cross IPC), core unavailable reads caller default fail closed; former Python judgement and word tables deleted.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/bool-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/bool_value.py"
      ],
      "wiring_status": "wired default on: bool value judgement (32+ production caller files incl. host_command allowlist, pump_binding, external_plugins, budget, channels; filter_value delegates)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads caller safe default, fail closed, no fabricated count verdict)",
      "jarvis_path": "src/dual_engine/count_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/count_value_judgement.py",
        "sidecar/src/count-value-judgement.ts",
        "src/common/count_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 329th batch A (2026-12-26): count value verdicts (finite non-negative integer, bool/None/malformed/negative land on caller default, above-ceiling clamps to 2^63-1) moved to TS sole authority sidecar/src/count-value-judgement.ts (IPC count.value); Python adapter probes value kind plus float() repr strings only, core unavailable reads caller safe default fail closed; former Python judgement deleted.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/count-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/count_value.py"
      ],
      "wiring_status": "wired default on: count value judgement (ai/employee, ai/evidence_chain, ai/opportunity_radar, ai/providers, ai/usage_meter, gateway/a3m production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads None or caller safe default, fail closed, no fabricated size verdict)",
      "jarvis_path": "src/dual_engine/size_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/size_value_judgement.py",
        "sidecar/src/size-value-judgement.ts",
        "src/common/size_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 328th batch A (2026-12-26): size value verdicts (bounded, or-default, clamped, bool/None/malformed refused, NaN/Inf never silently pick an endpoint) moved to TS sole authority sidecar/src/size-value-judgement.ts (IPC size.value); Python adapter probes value kind plus float() repr strings only, core unavailable reads None or caller safe default fail closed; former Python judgement deleted.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/size-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/size_value.py"
      ],
      "wiring_status": "wired default on: ratio value judgement (ops-console/personal-context/kernel-tools/providers-metrics/cost-tracker/a2b/evaluation/identity/voiceprint/advanced-config production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads None or caller safe default, fail closed, no fabricated ratio verdict)",
      "jarvis_path": "src/dual_engine/ratio_value_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/ratio_value_judgement.py",
        "sidecar/src/ratio-value-judgement.ts",
        "src/common/ratio_value.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 326th batch A (2026-12-26): ratio value verdicts (bounded/unit/percent, or-default, clamped unit, bool/None/malformed refused, NaN never clamps to maximum trust) moved to TS sole authority sidecar/src/ratio-value-judgement.ts (IPC ratio.value); Python adapter probes value kind plus float() repr strings only, core unavailable reads None or caller safe default fail closed; former Python judgement deleted.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/ratio-value-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/ratio_value.py"
      ],
      "wiring_status": "wired default on: ratio value judgement (ops-console/personal-context/kernel-tools/providers-metrics/cost-tracker/a2b/evaluation/identity/voiceprint/advanced-config production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads no usable amount, fail closed, no fabricated money verdict)",
      "jarvis_path": "src/dual_engine/money_amount_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/money_amount_judgement.py",
        "sidecar/src/money-amount-judgement.ts",
        "src/common/money_amount.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 325th batch A (2026-12-26): money amount verdicts (finite nonnegative / finite positive, bool/None/malformed refused) moved to TS sole authority sidecar/src/money-amount-judgement.ts (IPC money.amount); Python adapter probes value kind plus float() conversion only, core unavailable reads no usable amount fail closed; former Python judgement deleted.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/money-amount-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/money_amount.py"
      ],
      "wiring_status": "wired default on: money amount judgement (budget/employee/ops-console/cost/a2a/a3s/account-usage/models/evaluation/resource/registry/voice/advanced-config production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads limit 1/offset 0 fail closed, paginate raises, no fabricated page verdict)",
      "jarvis_path": "src/dual_engine/pagination_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/pagination_judgement.py",
        "sidecar/src/pagination-judgement.ts",
        "src/common/pagination.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 324th batch A (2026-12-26): pagination verdicts (limit/offset clamp with malformed fallback, paginate total normalisation, has_more, next_offset always progressing, truncated) moved to TS sole authority sidecar/src/pagination-judgement.ts (IPC list.pagination); Python adapter probes value kind plus int() conversion only, item slicing stays Python, core unavailable reads limit 1/offset 0 fail closed and paginate raises; former Python judgement deleted.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/pagination-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/pagination.py"
      ],
      "wiring_status": "wired default on: pagination judgement (conversation/distill/backup/account-memory/task-ledger/knowledge/audit/reminders/routines/workflow production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads expired/invalid, fail closed, no fabricated expiry verdict)",
      "jarvis_path": "src/dual_engine/expiry_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/expiry_judgement.py",
        "sidecar/src/expiry-judgement.ts",
        "src/common/expiry.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 323rd batch A (2026-12-26): expiry verdicts (unset vs malformed fail-closed, epoch boundary, nbf leeway, ISO aware exact-microsecond compare, naive/invalid expired) moved to TS sole authority sidecar/src/expiry-judgement.ts (IPC security.expiry); Python adapter probes value kind plus float()/ISO parse only, core unavailable reads expired/invalid fail closed; former Python judgement deleted.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/expiry-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/expiry.py"
      ],
      "wiring_status": "wired default on: expiry judgement (approvals, tokens, pairing codes, leases, cache, JWT exp/nbf production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable returns 1 worker, fail closed, no fabricated pool bounds verdict)",
      "jarvis_path": "src/dual_engine/pool_bounds_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/pool_bounds_judgement.py",
        "sidecar/src/pool-bounds-judgement.ts",
        "src/common/pool_bounds.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 322nd batch A (2026-12-26): pool bounds verdicts (worker count clamp to [1, cap], None/bool/malformed/0 sentinel fallback to bounded default, negative clamp to 1, huge ints exact via BigInt decimal-string facts) moved to TS sole authority sidecar/src/pool-bounds-judgement.ts (IPC pool.bounds); Python adapter probes value kind plus int() conversion only, core unavailable returns 1 worker fail closed; former Python judgement deleted.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/pool-bounds-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/pool_bounds.py"
      ],
      "wiring_status": "wired default on: pool bounds judgement (ai/employee, ai/goal_task_graph, kernels/execution, knowledge/ingest_jobs production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable returns generic fallback, fail closed, no fabricated error detail verdict)",
      "jarvis_path": "src/dual_engine/error_detail_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/error_detail_judgement.py",
        "sidecar/src/error-detail-judgement.ts",
        "src/common/error_detail.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 321st batch A (2026-12-26): error detail verdicts (safe message shape 1-200 code points in safe character classes, fallback selection by error code) moved to TS sole authority sidecar/src/error-detail-judgement.ts (IPC error.detail, global_legacy envelope); Python judgement in src/common/error_detail.py deleted, adapter probes typed facts only, exception text never crosses IPC, character-class probe stays Python, core unavailable returns generic fallback fail closed. Validator form after Paperclip MIT packages/shared/src/validators/*, upstream not copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/error-detail-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/error_detail.py"
      ],
      "wiring_status": "wired default on: error detail judgement (gateway/knowledge_enterprise production caller)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable reads as not restricted, fail closed, no fabricated acl verdict)",
      "jarvis_path": "src/dual_engine/acl_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/acl_judgement.py",
        "sidecar/src/acl-judgement.ts",
        "src/common/windows_acl.py",
        "src/common/fs_permissions.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 320th batch A (2026-12-26): acl verdicts (POSIX mode owner-only mask, Windows DACL protected bit, ACE type/inherited flag/current-user SID membership) moved to TS sole authority sidecar/src/acl-judgement.ts (IPC security.acl, global_legacy envelope); Python judgement in src/common/windows_acl.py + src/common/fs_permissions.py deleted, adapter probes typed facts only, path/SID text never cross IPC, stat/descriptor/ACE probes and chmod/ACL-write/secure-delete execution stay Python, core unavailable reads as not restricted fail closed. Validator form after Paperclip MIT packages/shared/src/validators/*, upstream not copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/acl-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/windows_acl.py",
        "src/common/fs_permissions.py"
      ],
      "wiring_status": "wired default on: acl judgement (secret store/auth/recovery/totp/voiceprint production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated totp verdict)",
      "jarvis_path": "src/dual_engine/totp_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/totp_judgement.py",
        "sidecar/src/totp-judgement.ts",
        "src/common/totp_core.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 319th batch A (2026-12-26): totp shell verdicts (digits/period params, Base32 secret shape and decoded length, counter range, verification code shape and window) moved to TS sole authority sidecar/src/totp-judgement.ts (IPC security.totp, global_legacy envelope); Python judgement in src/common/totp_core.py deleted, adapter probes typed facts only, secret/code text never cross IPC, type/character-class/padding/Base32 decode/space stripping probes and pyotp computation stay Python, core unavailable fails closed. Validator form after Paperclip MIT packages/shared/src/validators/*, upstream not copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/totp-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/totp_core.py"
      ],
      "wiring_status": "wired default on: totp judgement (gateway totp + security authentication production callers)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated api-debug verdict)",
      "jarvis_path": "src/dual_engine/tech_api_debug_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/tech_api_debug_judgement.py",
        "sidecar/src/tech-api-debug-judgement.ts",
        "src/tech_ops/api_debug.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 318th batch A (2026-12-26): api-debug verdicts (SSRF gate order space/method/scheme/embedded credentials/host/loopback bypass/allowlist/approval/resolved-address public gate, timeout clamp, body cap, assertion verdicts, response-header keep verdict) moved to TS sole authority sidecar/src/tech-api-debug-judgement.ts (IPC tech.api_debug, caller Space envelope); Python judgement in src/tech_ops/api_debug.py deleted, adapter probes typed facts only, URL/host/headers/body/expected values never cross IPC, URL parsing/loopback/allowlist membership/DNS resolution/address classification/conversion/equality/containment/path traversal stay Python, core unavailable fails closed. Validator form after Paperclip MIT packages/shared/src/validators/*, upstream not copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/tech-api-debug-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tech_ops/api_debug.py"
      ],
      "wiring_status": "wired default on: api-debug judgement (gateway tech_ops_api production caller)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated db-guard verdict)",
      "jarvis_path": "src/dual_engine/tech_db_guard_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/tech_db_guard_judgement.py",
        "sidecar/src/tech-db-guard-judgement.ts",
        "src/tech_ops/db_guard.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 317th batch A (2026-12-26): db-guard verdicts (read-only SQL gate order, Space gate, path containment gate, file gate, row/timeout clamp, truncated verdict) moved to TS sole authority sidecar/src/tech-db-guard-judgement.ts (IPC tech.db_guard, caller Space envelope); Python judgement in src/tech_ops/db_guard.py deleted, adapter probes typed facts only, SQL text/identifiers/paths/db names never cross IPC, scrub/word extraction/path resolution/sqlite execution stay Python, core unavailable fails closed. Validator form after Paperclip MIT packages/shared/src/validators/*, upstream not copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/tech-db-guard-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tech_ops/db_guard.py"
      ],
      "wiring_status": "wired default on: db-guard judgement (gateway tech_ops_api production caller)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated money-time verdict)",
      "jarvis_path": "src/dual_engine/money_time_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/money_time_judgement.py",
        "sidecar/src/money-time-judgement.ts",
        "src/common/money_time.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 316th batch A (2026-12-26): money-time verdicts (currency exponents, money validation/format, timestamp acceptance, zone-display acceptance, FX snapshot pair/source/freshness and half-even conversion) moved to TS sole authority sidecar/src/money-time-judgement.ts (IPC money.time, global_legacy envelope); Python judgement in src/common/money_time.py deleted, adapter probes typed facts only, timestamp/zone text and FX source never cross IPC, ISO parsing/zoneinfo/Decimal parsing stay Python, core unavailable fails closed. Validator form after Paperclip MIT packages/shared/src/validators/*, upstream not copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/money-time-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/money_time.py"
      ],
      "wiring_status": "wired default on: money-time judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated global-legacy verdict)",
      "jarvis_path": "src/dual_engine/global_legacy_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/global_legacy_judgement.py",
        "sidecar/src/global-legacy-judgement.ts",
        "src/common/global_legacy.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 315th batch A (2026-12-26): global-legacy claim-window verdicts (30-day window, deadline, visibility, SQL cutoff) moved to TS sole authority sidecar/src/global-legacy-judgement.ts (IPC space.legacy_claim, global_legacy envelope); Python judgement in src/common/global_legacy.py deleted, adapter probes typed facts only, space_id/date text never cross IPC, ISO parsing/SQL clause stay Python, core unavailable fails closed. Validator form after Paperclip MIT packages/shared/src/validators/*, upstream not copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/global-legacy-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/global_legacy.py"
      ],
      "wiring_status": "wired default on: global-legacy judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated upload-scan verdict)",
      "jarvis_path": "src/dual_engine/upload_scan_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/upload_scan_judgement.py",
        "sidecar/src/upload-scan-judgement.ts",
        "src/security/upload_scan.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 314th batch A (2026-12-26): upload-scan verdicts (entry/size/bomb-ratio thresholds, findings order, ClamAV sequencing, ok/scanner) moved to TS sole authority sidecar/src/upload-scan-judgement.ts (IPC security.upload_scan, global_legacy envelope); Python judgement in src/security/upload_scan.py deleted, adapter probes typed facts only, file bytes/filenames never cross IPC, zipfile/tarfile/ClamAV stay Python, core unavailable fails closed. Validator form after Paperclip MIT packages/shared/src/validators/*, upstream not copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/upload-scan-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/security/upload_scan.py"
      ],
      "wiring_status": "wired default on: upload-scan judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated calendar-store verdict)",
      "jarvis_path": "src/dual_engine/calendar_store_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/calendar_store_judgement.py",
        "sidecar/src/calendar-store-judgement.ts",
        "src/calendar_ledger/calendar_store.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 313th batch A (2026-12-26): calendar-store verdicts (validate title/range gates, imported-upsert convergence, empty account-set, import-row skip) moved to TS sole authority sidecar/src/calendar-store-judgement.ts (IPC calendar.store, account envelope); Python judgement in src/calendar_ledger/calendar_store.py deleted, adapter probes typed facts only, title/uid/account/dates never cross IPC, sqlite/icalendar stay Python, core unavailable fails closed. Validator form after Paperclip MIT packages/shared/src/validators/*, upstream not copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/calendar-store-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/calendar_ledger/calendar_store.py"
      ],
      "wiring_status": "wired default on: calendar-store judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated office-esign verdict)",
      "jarvis_path": "src/dual_engine/office_esign_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/office_esign_judgement.py",
        "sidecar/src/office-esign-judgement.ts",
        "src/office/esign.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 312th batch A (2026-12-26): office-esign verdicts (Space/text/sha gates, status transition table, no-self-approve, signer match) moved to TS sole authority sidecar/src/office-esign-judgement.ts (IPC office.esign, real Space envelope); Python judgement in src/office/esign.py deleted, adapter probes typed facts only, title/signer/contact/refs never cross IPC, hashing/sqlite store stay Python, core unavailable fails closed. Validator form after Paperclip MIT packages/shared/src/validators/*, upstream not copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/office-esign-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/office/esign.py"
      ],
      "wiring_status": "wired default on: office-esign judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated life-household verdict)",
      "jarvis_path": "src/dual_engine/life_household_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/life_household_judgement.py",
        "sidecar/src/life-household-judgement.ts",
        "src/life/household.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 311th batch A (2026-12-26): life-household verdicts (set_budget Space/account/expense-exists/month/cap gates, monthly_report selection/account ranking/over-budget flags) moved to TS sole authority sidecar/src/life-household-judgement.ts (IPC life.household, real Space envelope); Python judgement in src/life/household.py deleted, adapter probes typed facts only, text/amounts never cross IPC, Decimal/ledger/store stay Python, core unavailable fails closed. Validator form after Paperclip MIT packages/shared/src/validators/*, upstream not copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/life-household-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/life/household.py"
      ],
      "wiring_status": "wired default on: life-household judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated life-shopping verdict)",
      "jarvis_path": "src/dual_engine/life_shopping_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/life_shopping_judgement.py",
        "sidecar/src/life-shopping-judgement.ts",
        "src/life/shopping.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 310th batch A (2026-12-26): life-shopping verdicts (add_offer Space/qty/item/merchant/price/shipping/currency/source/recorded gates, compare selection/other-currency exclusion/stale/ranking/cheapest, auto_scraped and order_placed always False) moved to TS sole authority sidecar/src/life-shopping-judgement.ts (IPC life.shopping, real Space envelope); Python judgement in src/life/shopping.py deleted, adapter probes typed facts only, text/amounts never cross IPC, Decimal/date/store stay Python, core unavailable fails closed. Validator form after Paperclip MIT packages/shared/src/validators/*, upstream not copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/life-shopping-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/life/shopping.py"
      ],
      "wiring_status": "wired default on: life-shopping judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated life-trips verdict)",
      "jarvis_path": "src/dual_engine/life_trips_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/life_trips_judgement.py",
        "sidecar/src/life-trips-judgement.ts",
        "src/life/trips.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 265th batch A (2026-12-24): life-trips verdicts (create_trip Space/date-window/title/destination gates, add_item currency-before-Space/kind-set/time-window/cost gates, trip_summary day count/per-currency cost ordering/outside-window and conflict selection/unbooked count, list_trips count, booking_placed always False) moved to TS sole authority sidecar/src/life-trips-judgement.ts (IPC life.trips, real Space envelope with global_legacy for invalid claims); Python judgement in src/life/trips.py deleted, adapter probes in old order and extracts typed facts only (outcome enums, comparison/truthiness booleans, probe error stages, currency codepoints, indices), space/title/destination/booked_ref text and exception text never cross IPC and are refilled locally, _common coercion/Decimal/sorting comparison/JSON store probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/life-trips-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/life/trips.py"
      ],
      "wiring_status": "wired default on: life-trips judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated cost-routing verdict)",
      "jarvis_path": "src/dual_engine/cost_routing_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/cost_routing_judgement.py",
        "sidecar/src/cost-routing-judgement.ts",
        "src/ai/cost_routing.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 264th batch A (2026-12-24): cost-routing grade verdicts (looks_light normalises str(message or '').strip().lower(), empty False, greeting within 12 chars True, else light-intent keyword; grade_turn pinned for explicit model, hard for member-task/previous-tools/over-4000 tokens with G3 before G4, estimates only when context_tokens is None, light only at <=800 tokens with looks_light, hard otherwise) moved to TS sole authority sidecar/src/cost-routing-judgement.ts (IPC cost_routing.grade, global_legacy envelope); Python judgement in src/ai/cost_routing.py deleted, adapter probes in old order and extracts typed facts only (outcome enums, truthiness/comparison booleans and probe error stages), message text, cleaned text and exception text never cross IPC and are refilled locally, flag truthiness/context is-None/token estimate/threshold comparisons/string probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/cost-routing-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/cost_routing.py"
      ],
      "wiring_status": "wired default on: cost-routing judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated avatar-id verdict)",
      "jarvis_path": "src/dual_engine/avatar_id_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/avatar_id_judgement.py",
        "sidecar/src/avatar-id-judgement.ts",
        "src/avatar_state_adapters.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 263rd batch A (2026-12-24): avatar-id verdicts (None returns empty, non-str raises ValueError, strip first, empty/custom/jarvis-family-01..14 return the cleaned value, jarvis-family-00 rejected as the Jarvis master, everything else rejected with the cleaned value in the message, is_valid_avatar_id swallows only ValueError) moved to TS sole authority sidecar/src/avatar-id-judgement.ts (IPC avatar_id.validate, global_legacy envelope); Python judgement in src/avatar_state_adapters.py deleted, adapter probes in old order and extracts typed facts only (outcome enums, equality/truthiness booleans and probe error stages), avatar_id value, cleaned value and exception text never cross IPC and are refilled locally, is-None/isinstance/strip/equality/regex-match/membership probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/avatar-id-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/avatar_state_adapters.py"
      ],
      "wiring_status": "wired default on: avatar-id judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated no-window-flags verdict)",
      "jarvis_path": "src/dual_engine/no_window_flags_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/no_window_flags_judgement.py",
        "sidecar/src/no-window-flags-judgement.ts",
        "src/desktop/_platform.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 262nd batch A (2026-12-24): no-window-flags verdicts (only os.name == nt returns subprocess.CREATE_NO_WINDOW or the 0 missing-attribute default, non-nt returns 0 without probing subprocess, flag value returned as-is, probe exceptions/BaseException propagate) moved to TS sole authority sidecar/src/no-window-flags-judgement.ts (IPC desktop.no_window_flags, global_legacy envelope); Python judgement in src/desktop/_platform.py deleted, adapter probes in old order and extracts typed facts only (is_nt boolean, outcome enum and probe error stage), flag value and exception text never cross IPC and are refilled locally, os.name/equality/truthiness and CREATE_NO_WINDOW getattr probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/no-window-flags-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/desktop/_platform.py"
      ],
      "wiring_status": "wired default on: no-window-flags judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated listener-remove verdict)",
      "jarvis_path": "src/dual_engine/listener_remove_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/listener_remove_judgement.py",
        "sidecar/src/listener-remove-judgement.ts",
        "src/common/listeners.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 261st batch A (2026-12-24): listener-remove verdicts (removed returns True, ValueError including subclasses returns False, any other exception or BaseException propagates) moved to TS sole authority sidecar/src/listener-remove-judgement.ts (IPC listeners.remove, global_legacy envelope); Python judgement in src/common/listeners.py deleted, adapter probes in old order and extracts typed facts only (outcome enum, ValueError classification boolean and probe error stage), callback, list contents and exception text never cross IPC and are refilled locally, _listeners/remove attribute and remove-call probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/listener-remove-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/listeners.py"
      ],
      "wiring_status": "wired default on: listener-remove judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated alert-sinks verdict)",
      "jarvis_path": "src/dual_engine/alert_sinks_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/alert_sinks_judgement.py",
        "sidecar/src/alert-sinks-judgement.ts",
        "src/observability/alerts/sinks.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 260th batch A (2026-12-24): alert-sinks verdicts (console always present, Apprise only when configured channels truthy, dispatch builds only when no sinks given, per-sink Exception logged and swallowed while BaseException propagates, base send NotImplementedError, console send logs severity/name/message) moved to TS sole authority sidecar/src/alert-sinks-judgement.ts (IPC alerts.sinks, global_legacy envelope); Python judgement in src/observability/alerts/sinks.py deleted, adapter probes in old order and extracts typed facts only (truthiness booleans, outcome enums and probe error stages), alert content, channel URLs, sink objects and exception text never cross IPC and are refilled locally, ConsoleLogSink/configured_channels/AppriseSink/iteration/send/logger probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/alert-sinks-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/observability/alerts/sinks.py"
      ],
      "wiring_status": "wired default on: alert-sinks judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated stop-log verdict)",
      "jarvis_path": "src/dual_engine/stop_log_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/stop_log_judgement.py",
        "sidecar/src/stop-log-judgement.ts",
        "src/desktop/stop_log.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 259th batch A (2026-12-24): stop-log verdicts (source empty fallback, caller_pid None fallback else int coercion, at/time moment, graceful/forced tri-state, append describe-then-stamp with mkdir/open/write success True and OSError False) moved to TS sole authority sidecar/src/stop-log-judgement.ts (IPC gateway.stop_log, global_legacy envelope); Python judgement in src/desktop/stop_log.py deleted, adapter probes in old order and extracts typed facts only (presence booleans and outcome enums), source/pid/moment/stamp text, log paths, log line text and exception text never cross IPC and are refilled locally, int/time/localtime/strftime/source/flag/Path parent/mkdir/open/write probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/stop-log-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/desktop/stop_log.py"
      ],
      "wiring_status": "wired default on: stop-log judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated window-icon verdict)",
      "jarvis_path": "src/dual_engine/window_icon_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/window_icon_judgement.py",
        "sidecar/src/window-icon-judgement.ts",
        "src/desktop/window_icon.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 258th batch A (2026-12-24): window-icon verdicts (ICO root/fallback order, PNG candidate search, data-URI missing/OSError empty verdict, apply iconbitmap short-circuit with Exception fallback to PNG iconphoto) moved to TS sole authority sidecar/src/window-icon-judgement.ts (IPC window.icon, global_legacy envelope); Python judgement in src/desktop/window_icon.py deleted, adapter probes in old order and extracts typed facts only (candidate hit, presence and outcome booleans/enums), paths/icon bytes/base64 text/exception text never cross IPC and are refilled locally, app_root/cwd/Path/is_file/read_bytes/base64/iconbitmap/PhotoImage/iconphoto probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/window-icon-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/desktop/window_icon.py"
      ],
      "wiring_status": "wired default on: window-icon judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated tray-icons verdict)",
      "jarvis_path": "src/dual_engine/tray_icons_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/tray_icons_judgement.py",
        "sidecar/src/tray-icons-judgement.ts",
        "src/desktop/tray_icons.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 257th batch A (2026-12-24): tray-icons verdicts (candidate-directory priority, per-directory name order, placeholder fallback, write-only-when-absent) moved to TS sole authority sidecar/src/tray-icons-judgement.ts (IPC tray.icons, global_legacy envelope); Python judgement in src/desktop/tray_icons.py deleted, adapter probes in old order and extracts typed facts only (override presence, candidate existence and placeholder existence booleans), paths/state text/environment values/exception text never cross IPC and are refilled locally, environ/Path/is_file/mkdir/write_state_icon probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/tray-icons-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/desktop/tray_icons.py"
      ],
      "wiring_status": "wired default on: tray-icons judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated upgrade-version verdict)",
      "jarvis_path": "src/dual_engine/upgrade_version_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/upgrade_version_judgement.py",
        "sidecar/src/upgrade-version-judgement.ts",
        "src/upgrade/versioning.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 256th batch A (2026-12-23): upgrade-version verdicts (invalid-version refusal, source priority with per-source validation, per-source shape gates, is-newer selection) moved to TS sole authority sidecar/src/upgrade-version-judgement.ts (IPC upgrade.version, global_legacy envelope); Python judgement in src/upgrade/versioning.py deleted, adapter probes in old order and extracts typed facts only (existence, shape and parse-success/error-kind booleans), version strings/file contents/paths/exception text never cross IPC and are refilled locally, regex/packaging/tomllib/json/metadata probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/upgrade-version-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/upgrade/versioning.py"
      ],
      "wiring_status": "wired default on: upgrade-version judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated html-text verdict)",
      "jarvis_path": "src/dual_engine/html_text_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/html_text_judgement.py",
        "sidecar/src/html-text-judgement.ts",
        "src/common/html_text.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 255th batch A (2026-12-23): html-text verdicts (type/empty gates, lxml-missing and parse/FATAL error selection, head-first-title selection, tree-walk block assembly) moved to TS sole authority sidecar/src/html-text-judgement.ts (IPC html.text, global_legacy envelope); Python judgement in src/common/html_text.py deleted, adapter probes in old order and extracts typed facts only (booleans, tag-name hashes and text-token identities), HTML/text content/title/tag names/exception text never cross IPC and are refilled locally by token identity, lxml/tree-shape probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/html-text-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/html_text.py"
      ],
      "wiring_status": "wired default on: html-text judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated link-header verdict)",
      "jarvis_path": "src/dual_engine/link_header_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/link_header_judgement.py",
        "sidecar/src/link-header-judgement.ts",
        "src/common/link_header.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 254th batch A (2026-12-23): link-header verdicts (type/length/control-char/empty gates, no-entries and entry-URL rejection selection, rel-token selection, query-param first-value selection) moved to TS sole authority sidecar/src/link-header-judgement.ts (IPC link.header, global_legacy envelope); Python judgement in src/common/link_header.py deleted, adapter probes in old order and extracts typed facts only (booleans, lengths and token/key hashes), header value/entry URLs/rel tokens/query keys and values/exception text never cross IPC and are refilled locally by identity, httpx/url validation/parse_qs probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/link-header-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/link_header.py"
      ],
      "wiring_status": "wired default on: link-header judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated web-extract verdict)",
      "jarvis_path": "src/dual_engine/web_extract_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/web_extract_judgement.py",
        "sidecar/src/web-extract-judgement.ts",
        "src/common/web_extract.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 253rd batch A (2026-12-23): web-extract verdicts (type/empty gates, sanitize-error translation, input-too-large/trafilatura-unavailable/trafilatura-error/article-too-short fallback selection with fixed reasons, 200-char article minimum, metadata clean-to-None, status dict skeleton) moved to TS sole authority sidecar/src/web-extract-judgement.ts (IPC web.extract, global_legacy envelope); Python judgement in src/common/web_extract.py deleted, adapter probes in old order and extracts typed facts only (booleans and lengths), HTML/cleaned HTML/article text/title/author/date/version string/exception text never cross IPC and are refilled locally by identity, sanitize/trafilatura/lxml probes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/web-extract-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/web_extract.py"
      ],
      "wiring_status": "wired default on: web-extract judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated center-status verdict)",
      "jarvis_path": "src/dual_engine/center_status_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/center_status_judgement.py",
        "sidecar/src/center-status-judgement.ts",
        "src/integrations/center_status.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 252nd batch A (2026-12-23): center-status verdicts (center-None/probe-error collapse to False with probe-result passthrough, status dict skeleton with configured/not_configured selection and fixed route/risk) moved to TS sole authority sidecar/src/center-status-judgement.ts (IPC center.status, real Space envelope when space_id given else global_legacy); Python judgement in src/integrations/center_status.py deleted, adapter probes in old order and extracts typed facts only (booleans), center object/service id/space value/probe result/labels/lists/exception text never cross IPC and are refilled locally by identity, account_connected stays Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/center-status-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/integrations/center_status.py"
      ],
      "wiring_status": "wired default on: center-status judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated ISO-time verdict)",
      "jarvis_path": "src/dual_engine/iso_time_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/iso_time_judgement.py",
        "sidecar/src/iso-time-judgement.ts",
        "src/common/iso_time.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 251st batch A (2026-12-23): ISO-time verdicts (parse gate, order-key oldest collapse and naive-as-UTC stamp, or-none empty/ValueError collapse and optional UTC stamp) moved to TS sole authority sidecar/src/iso-time-judgement.ts (IPC iso.time, global_legacy envelope, legacy API carries no Space claim); Python judgement in src/common/iso_time.py deleted, adapter probes in old order and extracts typed facts only (booleans, probe error kind/source), timestamp text/parsed datetime/epoch/exception text never cross IPC and are refilled locally, dateutil isoparse stays Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/iso-time-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/iso_time.py"
      ],
      "wiring_status": "wired default on: ISO-time judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated artifacts-CLI verdict)",
      "jarvis_path": "src/dual_engine/artifacts_cli_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/artifacts_cli_judgement.py",
        "sidecar/src/artifacts-cli-judgement.ts",
        "src/artifacts/cli.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 250th batch A (2026-12-23): artifacts-CLI verdicts (byte-size dash fallback, workspace gate, by-key lookup/output selection, file/usage/cleanup output branches, row field shapes, main missing-db/open-error/dispatch/handler-outcome selection) moved to TS sole authority sidecar/src/artifacts-cli-judgement.ts (IPC artifacts.cli, global_legacy envelope, legacy API carries no Space claim); Python judgement in src/artifacts/cli.py deleted, adapter probes in old order and extracts typed facts only (truthiness/equality booleans, counts, probe error sources), paths/ids/row text/exception text/display strings never cross IPC and are refilled locally, argparse/SQLite index/report aggregation/table rendering/printing stays Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/artifacts-cli-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/artifacts/cli.py"
      ],
      "wiring_status": "wired default on: artifacts-CLI judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated search-token verdict)",
      "jarvis_path": "src/dual_engine/search_tokens_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/search_tokens_judgement.py",
        "sidecar/src/search-tokens-judgement.ts",
        "src/common/search_tokens.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 249th batch A (2026-12-23): search-token verdicts (token-run boundaries for no-space-script bigram runs vs word runs, run expansion to overlapping bigrams, query limit gate/dedupe/limit stop) moved to TS sole authority sidecar/src/search-tokens-judgement.ts (IPC search.tokens, global_legacy envelope, legacy API carries no Space claim); Python judgement in src/common/search_tokens.py deleted, adapter probes in old order and extracts typed facts only (per-character script/category class codes, truthiness/equality booleans, counts, probe error sources), text/tokens/exception text/reprs/display strings never cross IPC and are refilled locally, NFC normalization/lowercasing/regex character classification stays Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/search-tokens-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/search_tokens.py"
      ],
      "wiring_status": "wired default on: search-token judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated correction verdict)",
      "jarvis_path": "src/dual_engine/correction_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/correction_judgement.py",
        "sidecar/src/correction-judgement.ts",
        "src/intelligence/correction.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 248th batch A (2026-12-23): correction verdicts (retry-gate sensitive-action/attempt-cap/repeated-failure verdict priority, postmortem completeness and single-changed-variable gate, experience-ledger conflict detection and Space filtering) moved to TS sole authority sidecar/src/correction-judgement.ts (IPC intel.correction, real Space envelope, invalid Space claim under global_legacy); Python judgement in src/intelligence/correction.py deleted, adapter probes in old order and extracts typed facts only (truthiness/equality booleans, counts/class indices, probe error sources), Space/action/failure-class/experience text/exception text/reprs/display strings never cross IPC and are refilled locally, ledger storage/id counter stays Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/correction-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/intelligence/correction.py"
      ],
      "wiring_status": "wired default on: correction judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated build-info verdict)",
      "jarvis_path": "src/dual_engine/build_info_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/build_info_judgement.py",
        "sidecar/src/build-info-judgement.ts",
        "src/build_info.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 247th batch A (2026-12-23): build-info verdicts (file > environment > git > unknown source priority, build-info.json field extraction with commit/build_time presence gate, environment strip-or-None presence gate, git HEAD branch parsing, git log two-part/40-hex validation, cache/refresh gate, version_mismatch verdict, build_info_line unknown fallbacks) moved to TS sole authority sidecar/src/build-info-judgement.ts (IPC build.info, global_legacy envelope); Python judgement in src/build_info.py deleted, adapter probes in old order and extracts typed facts only (truthiness/equality/exception-class booleans, probe error sources), paths/version/commit/branch text/exception text/reprs/display strings never cross IPC and are refilled locally, file/environment/git subprocess execution stays Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/build-info-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/build_info.py"
      ],
      "wiring_status": "wired default on: build-info judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated dependency-probe verdict)",
      "jarvis_path": "src/dual_engine/dependency_probe_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/dependency_probe_judgement.py",
        "sidecar/src/dependency-probe-judgement.ts",
        "src/common/dependency_probe.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 246th batch A (2026-12-23): dependency-probe verdicts (find_spec present/missing per probed dependency, ImportError/ValueError swallowing to missing while anything else propagates, missing list in probed order, healthy/degraded health verdict, blocks_readiness any-blocking short-circuit) moved to TS sole authority sidecar/src/dependency-probe-judgement.ts (IPC dependency.probe, global_legacy envelope); Python judgement in src/common/dependency_probe.py deleted, adapter probes in old order and extracts typed facts only (spec-is-None/exception-class/truthiness booleans, entry index, probe error sources), module/package/capability text/exception text/reprs/display strings never cross IPC and are refilled locally, find_spec execution stays Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/dependency-probe-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/dependency_probe.py"
      ],
      "wiring_status": "wired default on: dependency-probe judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated sqlite-no-mmap verdict)",
      "jarvis_path": "src/dual_engine/sqlite_no_mmap_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/sqlite_no_mmap_judgement.py",
        "sidecar/src/sqlite-no-mmap-judgement.ts",
        "src/common/sqlite_no_mmap.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 245th batch A (2026-12-23): no-mmap verdicts (journal-mode readback normalisation and sqlite-error swallowing, delete/memory acceptance, bounded OperationalError switch retry, post-switch RuntimeError gate, pragma sequence, connect-failure close gate) moved to TS sole authority sidecar/src/sqlite-no-mmap-judgement.ts (IPC sqlite.no_mmap, global_legacy envelope); Python judgement in src/common/sqlite_no_mmap.py deleted, adapter probes in old order and extracts typed facts only (equality/truthiness/exception-class booleans, switch attempt count, probe error sources), mode text/exception text/reprs/path/pragma arguments never cross IPC and are refilled locally, sqlite3 execution stays Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/sqlite-no-mmap-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/sqlite_no_mmap.py"
      ],
      "wiring_status": "wired default on: sqlite-no-mmap judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated pid-probe verdict)",
      "jarvis_path": "src/dual_engine/pid_probe_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/pid_probe_judgement.py",
        "sidecar/src/pid-probe-judgement.ts",
        "src/common/pid_probe.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 244th batch A (2026-12-23): process-liveness verdicts (non-positive gate, self gate, platform branch, Windows 87/259 interpretation, POSIX ProcessLookupError/OSError interpretation, probe failure counts as alive) moved to TS sole authority sidecar/src/pid-probe-judgement.ts (IPC process.pid_probe, global_legacy envelope); Python judgement in src/common/pid_probe.py deleted, adapter probes in old order and extracts typed facts only (exact-int decimal text, comparison outcome booleans, probe error sources), exception text/reprs never cross IPC and are refilled locally, ctypes Win32 calls and os.kill stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/pid-probe-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/pid_probe.py"
      ],
      "wiring_status": "wired default on: pid-probe judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated system-metrics verdict)",
      "jarvis_path": "src/dual_engine/system_metrics_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/system_metrics_judgement.py",
        "sidecar/src/system-metrics-judgement.ts",
        "src/common/system_metrics.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 243rd batch A (2026-12-23): host/process system-metrics verdicts (interval/pid gates, percent finite/non-negative/clamp, RSS integer/non-negative, RSS/total percent, sampling-failure unification) moved to TS sole authority sidecar/src/system-metrics-judgement.ts (IPC system.metrics, global_legacy envelope); Python judgement in src/common/system_metrics.py deleted, adapter probes in old order and extracts typed facts only (kind booleans, probe error sources, numeric encodings), exception text/reprs never cross IPC and are refilled locally, psutil sampling stays Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/system-metrics-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/system_metrics.py"
      ],
      "wiring_status": "wired default on: system-metrics judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated dead-letter verdict)",
      "jarvis_path": "src/dual_engine/dead_letter_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/dead_letter_judgement.py",
        "sidecar/src/dead-letter-judgement.ts",
        "src/common/dead_letter.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 242nd batch A (2026-12-23): dead-letter hook registration verdicts moved to TS sole authority sidecar/src/dead-letter-judgement.ts (IPC hooks.dead_letter, global_legacy envelope); Python judgement in src/common/dead_letter.py deleted, adapter probes in old order and extracts typed facts only, hook object/table contents/exception text never cross IPC and are refilled locally, append execution stays Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/dead-letter-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/dead_letter.py"
      ],
      "wiring_status": "wired default on: dead-letter judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated percentile verdict)",
      "jarvis_path": "src/dual_engine/percentile_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/percentile_judgement.py",
        "sidecar/src/percentile-judgement.ts",
        "src/common/percentile.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 241st batch A (2026-12-23): percentile verdicts moved to TS sole authority sidecar/src/percentile-judgement.ts (IPC stats.percentile, global_legacy envelope); Python judgement in src/common/percentile.py deleted, adapter probes in old order and extracts typed facts only, sample values/text/records never cross IPC and are refilled locally, numpy percentile interpolation stays Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/percentile-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/percentile.py"
      ],
      "wiring_status": "wired default on: percentile judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated batch chunking verdict)",
      "jarvis_path": "src/dual_engine/chunking_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/chunking_judgement.py",
        "sidecar/src/chunking-judgement.ts",
        "src/common/chunking.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 240th batch A (2026-12-23): batch chunking verdicts moved to TS sole authority sidecar/src/chunking-judgement.ts (IPC batch.chunked, global_legacy envelope); Python judgement in src/common/chunking.py deleted, adapter probes in old order and extracts typed facts only, elements/text/records never cross IPC and are refilled locally, more-itertools chunked execution stays Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/chunking-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/chunking.py"
      ],
      "wiring_status": "wired default on: batch chunking judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated sliding window verdict)",
      "jarvis_path": "src/dual_engine/windowing_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/windowing_judgement.py",
        "sidecar/src/windowing-judgement.ts",
        "src/common/windowing.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 239th batch A (2026-12-23): sliding window verdicts moved to TS sole authority sidecar/src/windowing-judgement.ts (IPC window.sliding, global_legacy envelope); Python judgement in src/common/windowing.py deleted, adapter probes in old order and extracts typed facts only, elements/text/records never cross IPC and are refilled locally, more-itertools windowed execution stays Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/windowing-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/windowing.py"
      ],
      "wiring_status": "wired default on: sliding window judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated dated archive verdict)",
      "jarvis_path": "src/dual_engine/dated_archive_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/dated_archive_judgement.py",
        "sidecar/src/dated-archive-judgement.ts",
        "src/tasks/dated_archive.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 238th batch A (2026-12-23): dated archive verdicts moved to TS sole authority sidecar/src/dated-archive-judgement.ts (IPC archive.dated, global_legacy envelope); Python judgement in src/tasks/dated_archive.py deleted, adapter probes in old order and extracts typed facts only, dates/report text/run records/paths never cross IPC and are refilled locally, file IO and JSON codec work stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/dated-archive-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/dated_archive.py"
      ],
      "wiring_status": "wired default on: dated archive judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated text decode verdict)",
      "jarvis_path": "src/dual_engine/text_decode_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/text_decode_judgement.py",
        "sidecar/src/text-decode-judgement.ts",
        "src/common/text_decode.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 237th batch A (2026-12-23): text decode verdicts moved to TS sole authority sidecar/src/text-decode-judgement.ts (IPC text.decode, global_legacy envelope); Python judgement in src/common/text_decode.py deleted, adapter probes in old order and extracts typed facts only, raw bytes/decoded text/detected encoding name never cross IPC and are refilled locally, charset-normalizer detection and codec decodes stay Python probe work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/text-decode-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/common/text_decode.py"
      ],
      "wiring_status": "wired default on: text decode judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated life care verdict)",
      "jarvis_path": "src/dual_engine/life_care_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/life_care_judgement.py",
        "sidecar/src/life-care-judgement.ts",
        "src/life/care.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 236th batch A (2026-12-23): life care verdicts moved to TS sole authority sidecar/src/life-care-judgement.ts (IPC life.care, caller real Space envelope, invalid Space claim under global_legacy); Python judgement in src/life/care.py deleted, adapter probes in old order and extracts typed facts only, names/relations/date text/space and person ids never cross IPC and are refilled locally, JSON storage stays Python executor work, nothing sent externally, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/life-care-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/life/care.py"
      ],
      "wiring_status": "wired default on: life care judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated voice turns verdict)",
      "jarvis_path": "src/dual_engine/voice_turns_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/voice_turns_judgement.py",
        "sidecar/src/voice-turns-judgement.ts",
        "src/voice/turns.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 235th batch A (2026-12-23): voice turn verdicts moved to TS sole authority sidecar/src/voice-turns-judgement.ts (IPC voice.turns, global_legacy envelope); Python judgement in src/voice/turns.py deleted, adapter probes in old order and extracts typed facts only, transcript text/conversation and turn ids/event states/timing keys never cross IPC and are refilled locally, clock/uuid minting and in-memory store stay Python probe/executor work, core unavailable fails closed. Validator judgement form after Paperclip MIT packages/shared/src/validators/*, upstream not checked out or copied, no enterprise/ee paths.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/voice-turns-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/voice/turns.py"
      ],
      "wiring_status": "wired default on: voice turns judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated music playlists verdict)",
      "jarvis_path": "src/dual_engine/music_playlists_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/music_playlists_judgement.py",
        "sidecar/src/music-playlists-judgement.ts",
        "src/music/playlists.py"
      ],
      "license": "MIT",
      "license_file": "src/integrations/paperclip/LICENSE.txt (verbatim upstream LICENSE, md5 31cc2759948d61013f84ef7935e74560)",
      "modifications": "Dual-engine 302nd batch A (2026-12-25): music playlists verdicts (Space-required gate, playlist name/track title non-empty gates, add-track playlist existence gate, delete cascade-tracks gate, add-track position max+1) moved to the TS sole authority; Python old judgement deleted, probes only (stripped-text lengths, existence boolean, delete rowcount, max-position integer-or-null), space/name/title/id/artist/album/source-path/license-note text never cross IPC, SQLite/uuid/clock stay Python, Space envelope (global_legacy only for empty-Space refusal) with payload claim mismatch refused. Narrowing: bounded plain records with integer lengths/rowcount/max-position. 80000-case differential parity vs deleted Python, 0 mismatches, plus alt-seed 3000.",
      "notice_file": null,
      "port_type": "TypeScript core port (sidecar/src/music-playlists-judgement.ts) + Python adapter; validator judgement form, no verbatim copy",
      "upstream_paths": [
        "packages/shared/src/validators"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/music/playlists.py"
      ],
      "wiring_status": "wired default on: music playlists judgement"
    }
  ],
  "note": "Per-module SBOM registration (source of truth for the ported-upstream components). Merged into the root CycloneDX SBOM docs/compliance/sbom-cyclonedx.json by scripts/generate_sbom.py (ported-components step reads this file); do not hand-edit the generated root inventory.",
  "sbom_entry": "jarvis-f-paperclip-first-module",
  "upstream": {
    "commit": "76e93e69032b5e95ea6023fbfba7c8f02b5ffb77",
    "copyright": "Copyright (c) 2025 Paperclip AI",
    "license": "MIT",
    "notice": "none present at repository root at pinned commit",
    "project": "Paperclip",
    "repository": "paperclipai/paperclip",
    "trademark": "name used for source attribution only; no Paperclip branding, Cloud hosting, or paid services taken"
  }
}
````

#### `src/integrations/paperclip/LICENSE.txt` (md5 `31cc2759948d61013f84ef7935e74560`, 1069 bytes, verbatim)

````text
MIT License

Copyright (c) 2025 Paperclip AI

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
````

## Rakazo
移植包：`src/integrations/rakazo/`

#### `src/integrations/rakazo/THIRD_PARTY_NOTICES.md` (md5 `527476304748a56cfa48a7935a10bed9`, 15324 bytes, verbatim)

````markdown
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
````

#### `src/integrations/rakazo/SBOM-rakazo.json` (md5 `4f5b4cc524b9d300a58d10df14ff3e18`, 18429 bytes, verbatim)

````json
{
  "modules": [
    {
      "dependencies_introduced": [],
      "feature_flag": "JARVIS_RAKAZO_LAYOUT_ENABLED (default on; explicit off/garbage disables)",
      "jarvis_path": "src/integrations/rakazo/layout_ratios.py",
      "license": "Apache-2.0",
      "license_file": "src/integrations/rakazo/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Dual-engine seventy-eighth batch A: Python judgement deleted; adapter over sidecar/src/layout-ratios.ts (IPC layout.ratios, Rakazo Apache-2.0 @1cf4ae3 design/contract paths apps/web/src/pages/Shell.tsx, shell/chat/chat-column.tsx, pages/shell/resizable-side-panel.tsx) via src/dual_engine/layout_ratios.py. Flag value code points, decimal-string int width facts and truthiness booleans only cross IPC (no employee/session state, user text or credential); env reading/HTTP surface/rendering stay Python; core unavailable fails closed, never a fabricated layout.",
      "notice_file": "src/integrations/rakazo/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "dual-engine TS core port (design/contract semantics in sidecar; Python adapter only)",
      "upstream_paths": [
        "apps/web/src/pages/Shell.tsx",
        "shell/chat/chat-column.tsx",
        "pages/shell/resizable-side-panel.tsx"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/workbench.py"
      ],
      "wiring_status": "wired: GET /v1/workbench/layout-config read-only via TS layout-ratios core (flag default on, fail-closed; frontend consumes layout in ui2-clean/index.html)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "JARVIS_RAKAZO_EMAIL_TYPO_ENABLED (default on, explicit opt-out)",
      "jarvis_path": "src/integrations/rakazo/email_typo.py",
      "jarvis_paths": [
        "src/integrations/rakazo/email_typo.py",
        "sidecar/src/account-email.ts",
        "src/dual_engine/account_email.py"
      ],
      "license": "Apache-2.0",
      "license_file": "src/integrations/rakazo/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Dual-engine sixth batch: Python judgement deleted; adapter over sidecar/src/account-email.ts (IPC account.email, Rakazo Apache-2.0 @1cf4ae3 packages/core/src/account/email-typo.ts) via src/dual_engine/account_email.py. Flag gate retained; wired default-ON into POST /v1/companies/{company_id}/member-email/check via src/company_space/email_policy.py (advisory suggestion; core unavailable reports honest unknown, never fabricated).",
      "notice_file": "src/integrations/rakazo/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "true TS port in sidecar (upstream judgement verbatim); Python adapter only, no Python decision rules",
      "upstream_paths": [
        "packages/core/src/account/email-typo.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/company_space/email_policy.py",
        "src/gateway/company_space_api.py"
      ],
      "wiring_status": "wired: POST /v1/companies/{company_id}/member-email/check via email_policy.py (flag default on, advisory, fail-open)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "JARVIS_RAKAZO_ORGANIZATION_DOMAINS_ENABLED (default on, explicit opt-out)",
      "jarvis_path": "src/integrations/rakazo/organization_domains.py",
      "jarvis_paths": [
        "src/integrations/rakazo/organization_domains.py",
        "sidecar/src/account-email.ts",
        "src/dual_engine/account_email.py"
      ],
      "license": "Apache-2.0",
      "license_file": "src/integrations/rakazo/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Dual-engine sixth batch: Python judgement deleted; adapter over sidecar/src/account-email.ts (IPC account.email, Rakazo Apache-2.0 @1cf4ae3 packages/core/src/account/organization-domains.ts + signup-policy.ts MESSAGING_EMAIL_SUFFIX) via src/dual_engine/account_email.py. Flag gate retained; MAX cap is a contract mirror pinned to the TS core by test. Wired default-ON into allowed-domains validate + member-email check (advisory; core unavailable reports honest unknown).",
      "notice_file": "src/integrations/rakazo/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "true TS port in sidecar (upstream judgement verbatim); Python adapter only, no Python decision rules",
      "upstream_paths": [
        "packages/core/src/account/organization-domains.ts",
        "packages/core/src/account/signup-policy.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/company_space/email_policy.py",
        "src/gateway/company_space_api.py"
      ],
      "wiring_status": "wired: POST /v1/companies/{company_id}/allowed-domains/validate and member-email/check via email_policy.py (flag default on, advisory, fail-open)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (default on; no flag)",
      "jarvis_path": "src/integrations/rakazo/message_pages.py",
      "license": "Apache-2.0",
      "license_file": "src/integrations/rakazo/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Dual-engine eighth batch: Python judgement deleted; adapter over sidecar/src/message-pages.ts (IPC message.pages, Rakazo Apache-2.0 @1cf4ae3 apps/api/src/threads/thread-message-pages.ts loadMessagePage, directory licence apps/api/package.json Apache-2.0) via src/dual_engine/message_pages.py. Row content never crosses IPC (skeleton judged, Python fills text blocks by seq); caller principal isolation/SQL pre-limit retained; core unavailable fails closed, never a fabricated empty page; peer-run filtering has no Jarvis equivalent and is not faked.",
      "notice_file": "src/integrations/rakazo/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "dual-engine TS core port (upstream TS semantics in sidecar; Python adapter only)",
      "upstream_paths": [
        "apps/api/src/threads/thread-message-pages.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/conversation_store.py"
      ],
      "wiring_status": "wired: GET /v1/chat/history page_size/before/around_seq cursor page via TS message-pages core (default on, fail-closed), frontend loadHistory consumes olderCursor"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated computer status verdict)",
      "jarvis_path": "src/integrations/rakazo/computer_status.py",
      "license": "Apache-2.0",
      "license_file": "src/integrations/rakazo/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Dual-engine 224th batch A (2026-12-23): computer status verdicts moved to TS sole authority sidecar/src/computer-status-judgement.ts (IPC computer.status, global_legacy envelope); Python judgement deleted, adapter probes in old order staged per phase and extracts typed facts only, ids/names/payload values never cross IPC, core unavailable fails closed. toComputerStatus state normalisation/takeover-privacy in upstream ComputerStatus format; computer row derived from real desktop/browser/terminal state, no lease fabricated.",
      "notice_file": "src/integrations/rakazo/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "dual-engine TS core port (upstream judgement in sidecar; Python adapter only)",
      "upstream_paths": [
        "apps/api/src/computers/computer-status.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/gateway/desktop_control.py"
      ],
      "wiring_status": "wired: GET /v1/desktop-control/bots/{id}/computer status (default on), frontend computer panel consumes it"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (local desktop default OFF per Space; explicit per-Space opt-in in the registry)",
      "jarvis_path": "src/computer/lease.py",
      "license": "Apache-2.0",
      "license_file": "src/integrations/rakazo/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Dual-engine (Hughes 2026-12-19): Python registry is the single persistent truth (SQLite leases + per-Space desktop switch, fence/TTL, Space/company/Bot isolation); lifecycle transition decisions moved to the Node sidecar Rakazo core (computer-sidecar-rakazo module) -- the Python transition table and pure recovery/claim functions were deleted, not duplicated. Sidecar unavailable fails closed. No cloud/cua backend enabled.",
      "notice_file": "src/integrations/rakazo/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "dual-engine: Python persistence + TS transition engine",
      "upstream_paths": [
        "packages/adapters/src/computers/computer-execution-lease.ts",
        "packages/adapters/src/computers/computer-lifecycle.ts",
        "packages/adapters/src/computers/computer-recovery.ts",
        "packages/adapters/src/computers/computer-idle.ts",
        "packages/adapters/src/computers/computer-wake.ts",
        "packages/adapters/src/computers/computer-replacement.ts",
        "packages/adapters/src/computers/bot-computer-switch.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/ai/desktop_control/service.py",
        "src/automation/gate.py"
      ],
      "wiring_status": "wired: desktop session start/execute assert lease + per-Space switch (default off); automation gate checks the same registry; transition/wake/idle/replace verdicts come from the Node sidecar and are persisted here"
    },
    {
      "component_name": "computer-sidecar-rakazo",
      "dependencies_introduced": [],
      "feature_flag": "none (sidecar always supervised; unavailable = fail closed; local desktop still default OFF per Space)",
      "jarvis_path": "src/dual_engine/supervisor.py",
      "jarvis_paths": [
        "src/dual_engine/supervisor.py",
        "src/dual_engine/client.py",
        "src/dual_engine/protocol.py",
        "sidecar/src/protocol.ts",
        "sidecar/src/server.ts",
        "sidecar/src/computer-lease.ts",
        "sidecar/src/computer-recovery.ts",
        "sidecar/src/computer-idle.ts",
        "sidecar/src/approval/approval.ts",
        "src/dual_engine/computer.py",
        "sidecar/package.json",
        "sidecar/src/computer-lifecycle.ts",
        "sidecar/src/screen-lease.ts"
      ],
      "license": "Apache-2.0",
      "license_file": "src/integrations/rakazo/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Converged single sidecar (backend five-fusion batch 4): Rakazo lease/recovery/idle-wake TS cores run in the one Node sidecar (sidecar/, HMAC loopback IPC supervised by src.dual_engine.supervisor); the second stdio sidecar (src/computer/sidecar + sidecar_client.py) and its duplicate lifecycle/execution-lease/idle/recovery copies were deleted. Python registry persists verdicts (single state truth, sidecar stateless); Space/always-ask re-validation (approval/approval.ts) guards requests.",
      "notice_file": "src/integrations/rakazo/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "source port (TS, runs in Node sidecar)",
      "upstream_paths": [
        "packages/adapters/src/computers/computer-lifecycle.ts",
        "packages/adapters/src/computers/computer-execution-lease.ts",
        "packages/adapters/src/computers/computer-recovery.ts",
        "packages/adapters/src/computers/computer-idle.ts",
        "packages/adapters/src/computers/computer-wake.ts",
        "packages/adapters/src/computers/computer-replacement.ts",
        "packages/core/src/computers/computer-state.ts",
        "packages/core/src/node/screen-lease.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/computer/lease.py",
        "src/dual_engine/computer.py"
      ],
      "wiring_status": "wired: ComputerLeaseRegistry transition/wake/idle_sweep/replace and damage_recovery/is_abandoned_claim call the single supervised sidecar (default registry auto-wires supervisor; system.idle_sweep system op); stopped/emergency-stopped sidecar fails closed (integration tests tests/computer/test_computer_sidecar_dual_engine.py, Node tests sidecar/src/*.test.ts + sidecar/src/approval/approval.test.ts) + converged shard E surface computer.lifecycle/approval.face on same sidecar (semantic union 2026-12-19)"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed 503)",
      "jarvis_path": "src/dual_engine/natural_schedule.py",
      "jarvis_paths": [
        "src/dual_engine/natural_schedule.py",
        "sidecar/src/natural-schedule.ts",
        "src/tasks/natural_schedule.py"
      ],
      "license": "Apache-2.0",
      "license_file": "src/integrations/rakazo/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Dual-engine twelfth batch (2026-12-19): natural-language schedule judgement true-ported to TypeScript sole authority sidecar/src/natural-schedule.ts (IPC routines.natural, Space envelope guard, fail-closed 503 no fallback; unrecognised text keeps ValueError 422); Python src/tasks/natural_schedule.py judgement deleted including the _fields_cron bypass, adapter only over src/dual_engine/natural_schedule.py. Schedule judgement form after packages/core/src/routines/schedule.ts; preset cron construction reuses routines-schedule.ts cronFromPreset; bilingual grammar/descriptions/hints preserved verbatim (86-case differential parity vs deleted Python).",
      "notice_file": "src/integrations/rakazo/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "TypeScript core port (sidecar/src/natural-schedule.ts) + Python adapter; schedule judgement form, JARVIS grammar moved verbatim",
      "upstream_paths": [
        "packages/core/src/routines/schedule.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/natural_schedule.py",
        "src/gateway/routines.py",
        "src/gateway/workbench.py"
      ],
      "wiring_status": "wired default on: routine create/update + staged creation-draft natural-language schedule judgement"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed 503)",
      "jarvis_path": "src/dual_engine/reminder_time.py",
      "jarvis_paths": [
        "src/dual_engine/reminder_time.py",
        "sidecar/src/reminder-time.ts",
        "src/tasks/reminder_time.py"
      ],
      "license": "Apache-2.0",
      "license_file": "src/integrations/rakazo/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Dual-engine thirteenth batch (2026-12-19): reminder natural-language time judgement true-ported to TypeScript sole authority sidecar/src/reminder-time.ts (IPC reminders.parse, Space envelope guard, fail-closed 503 no fallback; ambiguous text keeps NeedsClarification 422); Python src/tasks/reminder_time.py judgement deleted, adapter only over src/dual_engine/reminder_time.py (local_timezone environment resolution stays as shape/seam). Schedule judgement form after packages/core/src/routines/schedule.ts; wall-clock conversion reuses routines-schedule.ts wallTime/instantOfWallTime (DST gap resolves to gap end, registered deviation from Python ZoneInfo fold=0); Chinese grammar/clarification questions preserved verbatim (400-case differential parity vs deleted Python, 0 mismatches).",
      "notice_file": "src/integrations/rakazo/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "TypeScript core port (sidecar/src/reminder-time.ts) + Python adapter; schedule judgement form, JARVIS grammar moved verbatim",
      "upstream_paths": [
        "packages/core/src/routines/schedule.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/tasks/reminder_time.py",
        "src/tasks/reminders.py",
        "src/gateway/reminders.py"
      ],
      "wiring_status": "wired default on: reminder create (validated space_id) + update (reminder current space_id) natural-language time judgement; unbound chat-tool/teach/service calls travel under global_legacy bucket"
    },
    {
      "dependencies_introduced": [],
      "feature_flag": "none (dual-engine core, always on; sidecar unavailable fails closed, call raises, no fabricated computer status verdict)",
      "jarvis_path": "src/dual_engine/computer_status_judgement.py",
      "jarvis_paths": [
        "src/dual_engine/computer_status_judgement.py",
        "sidecar/src/computer-status-judgement.ts",
        "src/integrations/rakazo/computer_status.py"
      ],
      "license": "Apache-2.0",
      "license_file": "src/integrations/rakazo/LICENSE.txt (verbatim upstream LICENSE)",
      "modifications": "Dual-engine 224th batch A (2026-12-23): computer status verdicts moved to TS sole authority sidecar/src/computer-status-judgement.ts (IPC computer.status, global_legacy envelope); Python judgement in src/integrations/rakazo/computer_status.py deleted, adapter probes in old order staged per phase and extracts typed facts only, ids/names/payload values never cross IPC, core unavailable fails closed. Judgement returns to its upstream language (apps/api/src/computers/computer-status.ts), no enterprise/ee paths.",
      "notice_file": "src/integrations/rakazo/NOTICE.txt (verbatim upstream NOTICE)",
      "port_type": "TypeScript core port (sidecar/src/computer-status-judgement.ts) + Python adapter",
      "upstream_paths": [
        "apps/api/src/computers/computer-status.ts"
      ],
      "vendored_or_third_party": [],
      "wired_into": [
        "src/integrations/rakazo/computer_status.py"
      ],
      "wiring_status": "wired: GET /v1/desktop-control/bots/{id}/computer status via TS computer-status core (default on, fail-closed), frontend computer panel consumes it"
    }
  ],
  "note": "Per-module SBOM registration (source of truth for the ported-upstream components). Merged into the root CycloneDX SBOM docs/compliance/sbom-cyclonedx.json by scripts/generate_sbom.py (ported-components step reads this file); do not hand-edit the generated root inventory.",
  "sbom_entry": "jarvis-f-rakazo-first-module",
  "upstream": {
    "commit": "1cf4ae3",
    "license": "Apache-2.0",
    "notice": "present at repository root; attribution retained in THIRD_PARTY_NOTICES.md",
    "project": "Rakazo",
    "repository": "elie222/rakazo",
    "trademark": "name used for source attribution only"
  }
}
````

#### `src/integrations/rakazo/LICENSE.txt` (md5 `274cfbec5fa8f893d7d9a9aeae9f7b62`, 9717 bytes, verbatim)

````text
Apache License
Version 2.0, January 2004
http://www.apache.org/licenses/

TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

1. Definitions.

"License" shall mean the terms and conditions for use, reproduction, and
distribution as defined by Sections 1 through 9 of this document.

"Licensor" shall mean the copyright owner or entity authorized by the
copyright owner that is granting the License.

"Legal Entity" shall mean the union of the acting entity and all other
entities that control, are controlled by, or are under common control with
that entity. For the purposes of this definition, "control" means (i) the
power, direct or indirect, to cause the direction or management of such
entity, whether by contract or otherwise, or (ii) ownership of fifty percent
(50%) or more of the outstanding shares, or (iii) beneficial ownership of
such entity.

"You" (or "Your") shall mean an individual or Legal Entity exercising
permissions granted by this License.

"Source" form shall mean the preferred form for making modifications,
including but not limited to software source code, documentation source, and
configuration files.

"Object" form shall mean any form resulting from mechanical transformation or
translation of a Source form, including but not limited to compiled object
code, generated documentation, and conversions to other media types.

"Work" shall mean the work of authorship, whether in Source or Object form,
made available under the License, as indicated by a copyright notice that is
included in or attached to the work (an example is provided in the Appendix
below).

"Derivative Works" shall mean any work, whether in Source or Object form,
that is based on (or derived from) the Work and for which the editorial
revisions, annotations, elaborations, or other modifications represent, as a
whole, an original work of authorship. For the purposes of this License,
Derivative Works shall not include works that remain separable from, or
merely link (or bind by name) to the interfaces of, the Work and Derivative
Works thereof.

"Contribution" shall mean any work of authorship, including the original
version of the Work and any modifications or additions to that Work or
Derivative Works thereof, that is intentionally submitted to Licensor for
inclusion in the Work by the copyright owner or by an individual or Legal
Entity authorized to submit on behalf of the copyright owner. For the
purposes of this definition, "submitted" means any form of electronic,
verbal, or written communication sent to the Licensor or its representatives,
including but not limited to communication on electronic mailing lists,
source code control systems, and issue tracking systems that are managed by,
or on behalf of, the Licensor for the purpose of discussing and improving
the Work, but excluding communication that is conspicuously marked or
otherwise designated in writing by the copyright owner as "Not a Contribution."

"Contributor" shall mean Licensor and any individual or Legal Entity on
behalf of whom a Contribution has been received by Licensor and subsequently
incorporated within the Work.

2. Grant of Copyright License. Subject to the terms and conditions of this
License, each Contributor hereby grants to You a perpetual, worldwide,
non-exclusive, no-charge, royalty-free, irrevocable copyright license to
reproduce, prepare Derivative Works of, publicly display, publicly perform,
sublicense, and distribute the Work and such Derivative Works in Source or
Object form.

3. Grant of Patent License. Subject to the terms and conditions of this
License, each Contributor hereby grants to You a perpetual, worldwide,
non-exclusive, no-charge, royalty-free, irrevocable (except as stated in
this section) patent license to make, have made, use, offer to sell, sell,
import, and otherwise transfer the Work, where such license applies only to
those patent claims licensable by such Contributor that are necessarily
infringed by their Contribution(s) alone or by combination of their
Contribution(s) with the Work to which such Contribution(s) was submitted.
If You institute patent litigation against any entity (including a
cross-claim or counterclaim in a lawsuit) alleging that the Work or a
Contribution incorporated within the Work constitutes direct or contributory
patent infringement, then any patent licenses granted to You under this
License for that Work shall terminate as of the date such litigation is
filed.

4. Redistribution. You may reproduce and distribute copies of the Work or
Derivative Works thereof in any medium, with or without modifications, and
in Source or Object form, provided that You meet the following conditions:

(a) You must give any other recipients of the Work or Derivative Works a
copy of this License; and

(b) You must cause any modified files to carry prominent notices stating
that You changed the files; and

(c) You must retain, in the Source form of any Derivative Works that You
distribute, all copyright, patent, trademark, and attribution notices from
the Source form of the Work, excluding those notices that do not pertain to
any part of the Derivative Works; and

(d) If the Work includes a "NOTICE" text file as part of its distribution,
then any Derivative Works that You distribute must include a readable copy
of the attribution notices contained within such NOTICE file, excluding
those notices that do not pertain to any part of the Derivative Works, in at
least one of the following places: within a NOTICE text file distributed as
part of the Derivative Works; within the Source form or documentation, if
provided along with the Derivative Works; or, within a display generated by
the Derivative Works, if and wherever such third-party notices normally
appear. The contents of the NOTICE file are for informational purposes only
and do not modify the License. You may add Your own attribution notices
within Derivative Works that You distribute, alongside or as an addendum to
the NOTICE text from the Work, provided that such additional attribution
notices cannot be construed as modifying the License.

You may add Your own copyright statement to Your modifications and may
provide additional or different license terms and conditions for use,
reproduction, or distribution of Your modifications, or for any such
Derivative Works as a whole, provided Your use, reproduction, and
distribution of the Work otherwise complies with the conditions stated in
this License.

5. Submission of Contributions. Unless You explicitly state otherwise, any
Contribution intentionally submitted for inclusion in the Work by You to the
Licensor shall be under the terms and conditions of this License, without
any additional terms or conditions. Notwithstanding the above, nothing
herein shall supersede or modify the terms of any separate license agreement
you may have executed with Licensor regarding such Contributions.

6. Trademarks. This License does not grant permission to use the trade
names, trademarks, service marks, or product names of the Licensor, except
as required for reasonable and customary use in describing the origin of the
Work and reproducing the content of the NOTICE file.

7. Disclaimer of Warranty. Unless required by applicable law or agreed to
in writing, Licensor provides the Work (and each Contributor provides its
Contributions) on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
KIND, either express or implied, including, without limitation, any
warranties or conditions of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or
FITNESS FOR A PARTICULAR PURPOSE. You are solely responsible for determining
the appropriateness of using or redistributing the Work and assume any risks
associated with Your exercise of permissions under this License.

8. Limitation of Liability. In no event and under no legal theory, whether
in tort (including negligence), contract, or otherwise, unless required by
applicable law (such as deliberate and grossly negligent acts) or agreed to
in writing, shall any Contributor be liable to You for damages, including
any direct, indirect, special, incidental, or consequential damages of any
character arising as a result of this License or out of the use or inability
to use the Work (including but not limited to damages for loss of goodwill,
work stoppage, computer failure or malfunction, or any and all other
commercial damages or losses), even if such Contributor has been advised of
the possibility of such damages.

9. Accepting Warranty or Additional Liability. While redistributing the
Work or Derivative Works thereof, You may choose to offer, and charge a fee
for, acceptance of support, warranty, indemnity, or other liability
obligations and/or rights consistent with this License. However, in
accepting such obligations, You may act only on Your own behalf and on Your
sole responsibility, not on behalf of any other Contributor, and only if
You agree to indemnify, defend, and hold each Contributor harmless for any
liability incurred by, or claims asserted against, such Contributor by
reason of your accepting any such warranty or additional liability.

END OF TERMS AND CONDITIONS

Copyright 2026 Rakazo contributors

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
````

#### `src/integrations/rakazo/NOTICE.txt` (md5 `4f5922bb4c20106ff6d10f751665f50b`, 1623 bytes, verbatim)

````text
Rakazo includes third-party code under the notices below.

Importing a Grok Bot (packages/core/src/agent-import/grok-bot.ts) adapts the
export prompt, reply repairs and export reading of
OpenMausBot's shared/grok-import.ts, https://github.com/milind-soni/OpenMausBot,
Copyright 2026 Milind Soni and OpenMausBot contributors, used under the Apache
License, Version 2.0.

That code in turn adapts the agent-importers plugin in hermes-official-plugins,
https://github.com/NousResearch/hermes-official-plugins, Copyright (c) 2026
Nous Research, used under the MIT License:

  Permission is hereby granted, free of charge, to any person obtaining a copy
  of this software and associated documentation files (the "Software"), to deal
  in the Software without restriction, including without limitation the rights
  to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
  copies of the Software, and to permit persons to whom the Software is
  furnished to do so, subject to the following conditions:

  The above copyright notice and this permission notice shall be included in
  all copies or substantial portions of the Software.

  THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
  IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
  FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
  AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
  LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
  OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
  SOFTWARE.
````
