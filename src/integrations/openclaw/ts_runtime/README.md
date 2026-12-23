# TS Runtime — OpenClaw agent-core direct-run port (corefusion4 shard D)

Hughes dual-engine ruling (2026-12-19): Node sidecar introduced, TS mature
cores run directly; Space layer added after the core port, before any
merge/default-on. This directory is **not wired and not default-on**.

## Candidate decision (sole Runtime authority candidate)

| Candidate | Evidence | Decision |
|---|---|---|
| OpenClaw `packages/agent-core` (MIT `66c4daa`, 79 files/23 tests) + `llm-core` (23) + `normalization-core` (62) | Pure agent loop with injected `AgentCoreRuntimeDeps` (streamSimple/completeSimple); no gateway coupling | **Sole TS Runtime loop candidate — vendored complete below** |
| OpenClaw `src/agents/embedded-agent-runner` (839 files/407 tests), `harness` (259), `subagents` (526) | Gateway/channel/session coupled | Not transplanted whole; later pieces only via agent-core seam |
| Rakazo `packages/adapters/src/runtime` (168/83) + `runs` (218/108), Apache-2.0 `1cf4ae3` | Built on external `@earendil-works/pi-agent-core`, Prisma/adapters closure | Run-assembly/checkpoint candidate only, not loop authority |
| OpenMausBot `server/drivers` (608/295) + `harness` (26/13), Apache-2.0 `a6a2b8b`, `enterprise/` untouched | ACP/provider driver registry, Electron-coupled | External-driver hosting candidate only, not loop authority |

Orchestrator: no TS candidate replaces JARVIS `src/ai/orchestration.py`
(TeamOrchestrator) as delegation truth in this batch; the sidecar executes
single-bot runs, delegation stays in Python (single truth). JARVIS
duplication surface registered for later convergence: `agent_runtime.py`
(additive over kernels ExecutionEngine), `collaboration.py`,
`committee.py`, `team/dispatcher.py`, `resident_pump.py`,
`workflow/engine.py`, planner five-piece, LangGraph shadow.

## What is vendored (complete, verbatim except mechanical adaptation)

`vendor/openclaw/{agent-core,llm-core,normalization-core}` — all 164 files
from upstream `66c4daa` (src + tests + package.json), plus upstream
`LICENSE`, `THIRD_PARTY_NOTICES.md`, `standalone-runtime-profile.{mjs,d.mts}`
(imported by llm-core validation). Mechanical adaptations only, no logic
changes: package.json `exports` dist→src, `workspace:*`→`file:../…`,
relative `.js`→`.ts` import specifiers (113 files) so Node ≥24
`--experimental-transform-types` runs the TS directly without a build step.

## Remaining seam (registered, not mocked)

`@openclaw/agent-core` / `agent-loop` entry imports 4 symbols from
`@openclaw/ai` (Provider runtime, 410 files — Provider authority line,
not duplicated here): `prepareSystemPrompt`,
`providerToolResultObserver` (`internal/shared`),
`isResponsesOutputLimitToolCallError` (`diagnostics`),
`createEmptyTransportUsage` (`transports`); test support also uses
`createAssistantMessageEventStream` (`event-stream`). Until the Provider
port or the dual-engine foundation supplies this package, the loop entry
fails closed with module-not-found; subpath cores (validation, compaction,
llm-core, normalization-core) already run — see `smoke.mjs`.

## IPC contract (settled part, Python guard)

`../ts_runtime_contract.py`: HMAC-authenticated envelopes (per-boot secret
never in payload, freshness window, bounded nonce replay cache),
credential references only (`vault://…`, plaintext secret fields rejected
nested), approval bypass fields rejected, sensitive categories
(external_send/publish/spending/contract/payment/credential_use) require
a non-bot approver, Space/bot/run must match the originating run,
Python-owned run state machine (terminal states immutable). Transport,
sidecar lifecycle/health/rollback belong to the dual-engine foundation
(`dual-engine/gate-20261219`, no commits at audit time) — not duplicated.

## Equivalence test list (before merge/default-on)

1. Upstream vitest suites vendored with the code (agent-core 23 test files,
   llm-core, normalization-core) run green under the sidecar Node version.
2. `smoke.mjs` subpath imports + validateToolCall/compaction behavior.
3. Python contract negative tests (`tests/integrations/test_ts_runtime_contract.py`, 33).
4. Space/approval negative tests after the Space layer lands (Hughes order:
   core first, Space after; no merge/default-on before this).
5. Credential-reference-only audit: no plaintext key crosses IPC or logs.
6. Sidecar kill/restart: run state recovered from Python truth, no
   duplicate tool execution (idempotency_key), no duplicate channel send.
7. Budget/usage events from sidecar land in the single budget engine.

## SBOM / license

See `SBOM-ts-runtime.json`. Upstream MIT (OpenClaw Foundation), LICENSE and
THIRD_PARTY_NOTICES vendored verbatim. New runtime deps pinned:
`typebox@1.4.5`, `libphonenumber-js@1.13.17` (upstream-pinned versions;
license files to be captured into root compliance at merge).


## Tier1-B update (2026-12-22, branch fix/tier1b-openclaw-runtime-20261222)

Three prerequisites checked against `dual_engine_registry.RUNTIME_CONTRACT`:

1. **@openclaw/ai seam — supplied, real port not stub.** The four symbols
   live in small upstream files with clean closures, vendored verbatim
   into `vendor/openclaw/ai/` (provider-options carrier;
   system-prompt-cache-boundary + prompt-cache-stability +
   sanitize-unicode; openai-responses-terminal-usage +
   openai-cache-split; usage createZeroUsage) behind JARVIS-written
   re-export faces (`internal/shared`, `diagnostics`, `transports`,
   `event-stream`). Test support (provider-model, assistant-output,
   usage) and repo helpers (test/helpers async-iterable/promise,
   src/shared/deferred, scripts/lib workspace-package-entries) also
   vendored. `smoke.mjs` green incl. agent-loop entry import.
2. **Dependencies pinned + licenses captured** (typebox 1.4.5 MIT,
   libphonenumber-js 1.13.17 MIT/Apache metadata, files in
   `vendor/licenses/`, registered in `SBOM-ts-runtime.json`).
   **Not yet accepted into the sidecar bundle**: sidecar payload is
   source-only (.ts/.json/.md/.nvmrc whitelist, node_modules does not
   ship, zero-dependency registered in manifest/SBOM/payload gate).
   Shipping needs a packaging decision (vendor dep sources into
   sidecar vs bundle node_modules + gate changes).
3. **Upstream vitest (5.0.5, upstream-pinned) runnable subset green**:
   48/56 files, 883 tests passed (normalization-core 25/26 files 506
   tests; llm-core 6/7; agent-core 17/23 incl. agent-loop main 40).
   Not green as a whole: 1 repo-layout test fails
   (normalization package-exports expects `packages/` cwd layout),
   8 suites need gateway/provider/run-node-script code not vendored
   (agent-loop async-tools/degenerate/prepare-arguments/
   responses-continuation/retention, truncate.retention,
   llm event-stream retention). Node v24.22.1 local (pinned 24.24.0
   not re-verified here).

**Wiring blocker beyond the three prerequisites**: agent-core host
must inject `streamSimple`/`completeSimple` (credentialed model
provider) and tool `execute` functions. Current contract: sidecar
holds zero credentials, `vault://` references only. Real wiring
needs a ruling: (a) Python reverse-callback IPC for model stream +
tool execution + approval + budget (new IPC surface), or (b) sidecar
resolves vault credentials itself (breaks zero-holding contract).
Until then `agent.step` stays 503 `runtime_not_wired`,
`RUNTIME_WIRED=false`, and the Python loop
(`src/ai/agent_runtime.py`) is not deleted. Install note: nested
`vendor/openclaw/*/node_modules` must be removed after workspace
install -- Node refuses type stripping under node_modules paths.

## Host reverse-callback IPC (2026-12-23, ruling option (a))

Implemented: `sidecar/src/runtime/host-callback.ts` (sidecar proxy:
streamSimple/tool/approval/budget via host.request frames, pre-send
credential/bypass/cross-Space scan) + `src/dual_engine/host_callback.py`
(Python host dispatcher: kind/space/employee binding, sensitive-tool
approval gate, audit sink, sanitised handler errors, missing handler
fail-closed). Negative tests both sides green (node 13 incl. contract
suite; python 5 direct-loaded, pytest sparse tree unavailable).
`agent.step` remains 503 `runtime_not_wired` and the Python loop is
not deleted until ruling acceptance: vendor dep sources in bundle,
8 upstream suites green, true provider stream, Windows, pinned Node.

## Vendor slice A (2026-12-23, branch openclaw-vendor-20261223)

`typebox@1.4.5` + `libphonenumber-js@1.13.17` source closures are
vendored in `vendor/deps/` (see `vendor/deps/README.md` for the exact
registered subset, provenance integrity and placement ruling) and
ship with the app tree (`src/`), never as `node_modules`. All bare
`typebox` / `libphonenumber-js` specifiers in the vendored cores are
rewritten to relative imports; the npm `dependencies` entries are
removed from this package and the three core `package.json` files
(dev-only `vitest`/`ws` remain for the upstream suites). Registered
in `packaging/dual-engine-manifest.json` (`vendored_dependencies`),
`compliance/DUAL-ENGINE-SBOM.json` + root SBOM, NOTICES section 8;
payload gate `vendored_deps_problems` pins both trees by file count
+ tree sha256 and rejects bare specifiers / `node_modules`.
Sidecar payload and its zero-dependency contract are unchanged;
`agent.step` remains 503 `runtime_not_wired` and the Python loop is
not deleted. Remaining acceptance: 8 upstream suites needing
gateway/provider/run-node-script code, true provider stream,
Windows real machine, pinned Node 24.24.0.

Provider slice B (2026-12-23): `src/dual_engine/host_model_stream.py`
is the real `model.stream` host handler -- provider resolved only in
Python via Model Hub (`provider_for_agent`, vault-backed credential
into Python memory only; sidecar-proposed `credential_ref` never
selects a credential), text chunks only back. Dispatcher now also
gates spend kinds on the host budget checker, verifies sensitive-tool
approvals against the host approval verifier (claimed approval_id
alone is not truth), validates `credential_ref` shape, and scans
handler results for plaintext credential fields. Negatives green
(python 15 passed; node 13). True provider stream is UNVERIFIED: no
Hughes-connected Model Hub provider on the dev machine (Key decision
is his); the env-gated acceptance test
(`JARVIS_OPENCLAW_PROVIDER_ACCEPTANCE=1`) skips honestly until one is
connected. `agent.step` stays 503.

## 8-suites slice C (2026-12-23, OpenClaw acceptance restart)

Audit: `JOURNAL-openclaw-8suites-audit-20261223.md` (programme dir).
Result: upstream vitest 48/56 -> 52/56 files green (node v24.22.1
local, pinned 24.24.0 still unverified; four newly green files run
serially, 13 tests; agent-loop.retention child timed out once at the
15s helper bound under host load ~20-35 and passed on single-file
rerun, 9.5s -- load flake, bound kept at upstream semantics).

- `agent-loop.prepare-arguments.test.ts`: import adapted to the
  already-vendored `./errors.ts` (upstream plugin-sdk file is a pure
  re-export of that class). Zero vendor, assertions unchanged.
- Retention trio (`agent-loop.retention`, `truncate.retention`,
  llm-core `event-stream`): `vendor/test/helpers/run-node-script.ts`
  is a JARVIS-written minimal **test-only** helper (~110 lines,
  `node --expose-gc` spawn, 64KB bounded output, 15s timeout,
  abort-signal kill). The upstream helper was rejected: its closure
  (managed-child-process + runtime-worker-url/daemon surface) is a
  second process-management authority. The helper is not vendored
  upstream code, is imported only by tests, and never ships in the
  sidecar payload. Child entries verified directly: Node type
  stripping covers the agent-core closure and the bare
  `@openclaw/ai/event-stream` import resolves through the workspace
  links when dev `node_modules` is installed (never committed).
- Registered not-applicable (4, deliberately not green, no fake
  build scripts, no provider/gateway/session vendoring):
  1. `normalization-core/package-exports.test.ts` -- asserts the
     upstream monorepo build layout (`dist/*.mjs`, `scripts.build`,
     `packages/` cwd); the vendor form is intentionally src-direct
     with no dist build. Tests layout, not vendored behaviour.
  2. `agent-loop.degenerate-output.test.ts` -- needs the upstream
     OpenAI-completions transport + provider layer (env-api-keys
     reads Keys from env, conflicting with sidecar zero-credential /
     Model Hub sole Key authority). Equivalent risk is covered by
     the host model-stream contract tests + true provider stream
     acceptance.
  3. `agent-loop.responses-continuation.test.ts` -- provider-layer
     Responses continuation/replay (+ model-catalog package);
     belongs to Model Hub / host-callback acceptance, not vendoring.
  4. `agent-loop.async-tools.test.ts` -- provider + gateway-client +
     sessions/subagents/cron/bash registries, overlapping JARVIS
     task/approval/Space sole authority. Async tool/yield semantics
     are host tool-callback responsibility here; an adapted rewrite
     is optional P2 only if it becomes an `agent.step` wiring gate,
     and would be registered as adapted, not upstream-green.

`agent.step` remains 503 `runtime_not_wired`; the four registrations
are not wiring prerequisites. Remaining acceptance: true provider
stream (Hughes Model Hub Key decision), Windows real machine,
pinned Node 24.24.0, CI full tree.
