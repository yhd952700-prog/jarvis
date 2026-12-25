// TS Runtime contract for the JARVIS dual-engine Node sidecar.
//
// Single host, single IPC, single truth: this module is a dispatch
// face for the one converged sidecar (sidecar/src/server.ts +
// protocol.ts METHOD_SCHEMAS registration shape: op methods take
// {space_id, op, payload} and return {outcome}; the signed envelope
// space must match params space exactly). It creates no second
// sidecar, no second transport and no second state store.
//
// Registration (core-fusion batch 4 shard D, semantic absorption
// into integration): protocol.ts registers exactly one schema
// ("runtime.agent": RUNTIME_METHOD_SCHEMA, defined once here) and
// server.ts exactly one case (space-match check, then
// dispatchRuntime wrapped as {outcome}). The method is registered;
// agent.step execution is still refused fail-closed below --
// never faked. Python mirror guard: src/dual_engine/runtime.py
// validate_runtime_job (existing contract authority).
//
// Authority split (dual-engine registry, 14 duties): Runtime
// execution = Node sidecar; Orchestrator delegation truth, run /
// task / session / approval state and approval decisions = Python.
// This face only executes a single already-decided Bot run step; it
// cannot delegate, dispatch tasks, write state or self-approve.
//
// Vendor trigger (not hard-stuffed): OpenClaw packages/agent-core +
// llm-core + normalization-core (MIT, 66c4daa) is the sole Runtime
// candidate, prepared in corefusion4 shard D (c75ec23c, 164 files,
// ~20 MB with upstream tests). It is NOT in sidecar zero-dependency
// form: it needs typebox 1.4.5 + libphonenumber-js 1.13.17 and the
// agent-loop entry still lacks four @openclaw/ai symbols
// (prepareSystemPrompt, providerToolResultObserver,
// isResponsesOutputLimitToolCallError, createEmptyTransportUsage)
// owned by the Provider line. Vendor it into sidecar/src/runtime/
// only when (a) the @openclaw/ai seam is supplied by the Provider
// authority or formally stubbed fail-closed, (b) the two npm
// dependencies are pinned, license-captured into the root SBOM /
// NOTICES and accepted into the sidecar bundle, and (c) upstream
// tests run green in the sidecar environment. Until then
// RUNTIME_WIRED stays false and every agent.step refuses.
//
// Zero third-party dependencies; erasable types only, so Node >= 24
// runs this file directly (same rule as protocol.ts / server.ts).

export const RUNTIME_METHOD = "runtime.agent";
export const RUNTIME_CAPABILITY = "agent.step";
export const RUNTIME_WIRED = false;

// Schema in protocol.ts opMethod(1) shape, defined once here so the
// merge registers this exact object instead of a second copy.
export const RUNTIME_METHOD_SCHEMA = {
  params: {
    type: "object",
    required: ["space_id", "op", "payload"],
    properties: {
      space_id: { type: "string", minLength: 1, maxLength: 128 },
      op: { type: "string", minLength: 1, maxLength: 64 },
      payload: { type: "object" },
    },
    additionalProperties: false,
  },
  result: {
    type: "object",
    required: ["outcome"],
    properties: { outcome: { type: "object" } },
    additionalProperties: false,
  },
} as const;

// State-write ops: the contract layer has no such methods (mirror of
// FORBIDDEN_STATE_WRITE_METHODS in src/dual_engine/runtime.py, plus
// run/memory writes). Receiving one is a dual-write attempt.
export const RUNTIME_STATE_WRITE_OPS: ReadonlySet<string> = new Set([
  "state.write",
  "task.create",
  "task.update",
  "task.delete",
  "session.create",
  "session.update",
  "session.delete",
  "approval.create",
  "approval.decide",
  "memory.write",
  "run.create",
  "run.update",
  "run.delete",
]);

// Delegation ops belong to the Python orchestrator (duty 3); the
// sidecar executes decided sub-tasks, it never splits or assigns.
export const RUNTIME_DELEGATION_OPS: ReadonlySet<string> = new Set([
  "orchestrator.delegate",
  "task.dispatch",
  "task.delegate",
  "bot.delegate",
  "run.delegate",
]);

// Categories that always need a human approval decision (Hughes
// boundary: sensitive external send/publish always asks; spending /
// contracts / payments are owner-reserved). Mirror of the Python
// guard in src/dual_engine/runtime.py.
export const RUNTIME_SENSITIVE_CATEGORIES: ReadonlySet<string> = new Set([
  "external_send",
  "publish",
  "spending",
  "contract",
  "payment",
  "credential_use",
]);

const SECRET_KEYS: ReadonlySet<string> = new Set([
  "api_key",
  "apikey",
  "access_token",
  "refresh_token",
  "token",
  "password",
  "secret",
  "client_secret",
  "private_key",
  "authorization",
  "credential",
  "credentials",
  "key_value",
  "plaintext_key",
]);

const BYPASS_KEYS: ReadonlySet<string> = new Set([
  "auto_approve",
  "skip_approval",
  "bypass_approval",
  "approval_override",
  "pre_approved",
]);

const CREDENTIAL_REF = /^vault:\/\/[A-Za-z0-9][A-Za-z0-9._\-/]{0,127}$/;

// Error shape mirrors protocol.ts RpcError (code/status/retryable)
// plus a machine-readable reason, like the other dispatch faces
// server.ts wraps into CONTRACT_INVALID.
export class RuntimeContractError extends Error {
  code: string;
  status: number;
  retryable: boolean;
  reason: string;

  constructor(reason: string, message: string, status: number = 403) {
    super(message);
    this.name = "RuntimeContractError";
    this.code = status === 503 ? "SIDECAR_UNAVAILABLE" : "CONTRACT_INVALID";
    this.status = status;
    this.retryable = false;
    this.reason = reason;
  }
}

function fail(reason: string, message: string, status?: number): never {
  throw new RuntimeContractError(reason, message, status);
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

// Nested scan: plaintext credential fields and approval-bypass flags
// are refused anywhere in the payload. Messages never echo values.
function scanForbidden(value: unknown, path: string): void {
  if (Array.isArray(value)) {
    value.forEach((item, index) => scanForbidden(item, `${path}[${index}]`));
    return;
  }
  if (!isRecord(value)) return;
  for (const [key, entry] of Object.entries(value)) {
    const lowered = key.toLowerCase();
    if (SECRET_KEYS.has(lowered)) {
      fail(
        "plaintext_credential",
        `plaintext credential field at ${path}.${key}; vault:// references only`,
      );
    }
    if (BYPASS_KEYS.has(lowered) && entry) {
      fail("approval_bypass", `approval bypass field at ${path}.${key}`);
    }
    scanForbidden(entry, `${path}.${key}`);
  }
}

const SPACE_CLAIM_FIELDS: ReadonlySet<string> = new Set([
  "space_id", "delegate_space_id", "target_space_id",
]);

// Recursive claim scans (slice B audit): nested space claims and
// nested credential_ref shapes fail closed like top-level ones.
function scanClaims(value: unknown, spaceId: string): void {
  if (Array.isArray(value)) {
    value.forEach((item) => scanClaims(item, spaceId));
    return;
  }
  if (!isRecord(value)) return;
  for (const [key, entry] of Object.entries(value)) {
    if (SPACE_CLAIM_FIELDS.has(key) && entry !== undefined && entry !== null
        && entry !== spaceId) {
      fail("cross_space", `payload ${key} does not match run space`);
    }
    if (key === "credential_ref" && entry !== undefined && entry !== null
        && (typeof entry !== "string" || !CREDENTIAL_REF.test(entry))) {
      fail("credential_ref_invalid", "credential_ref must be a vault:// reference");
    }
    scanClaims(entry, spaceId);
  }
}

export interface RuntimeRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

export function runtimeCapabilityDescriptor(): Record<string, unknown> {
  return {
    capability: RUNTIME_CAPABILITY,
    method: RUNTIME_METHOD,
    wired: RUNTIME_WIRED,
    engine: "node_sidecar",
    state_authority: "python",
    orchestrator: "python",
    vendor: {
      upstream: "openclaw/openclaw packages/agent-core+llm-core+normalization-core",
      upstream_commit: "66c4daa2e1182e05f4b58a4629e603a9e7b3ce5b",
      license: "MIT",
      prepared_in: "corefusion4 shard D c75ec23c (164 files, not bundled)",
      dependencies: ["typebox@1.4.5", "libphonenumber-js@1.13.17"],
      blocked_on:
        "host reverse-callback IPC landed 2026-12-23 (host-callback.ts + src/dual_engine/host_callback.py); remaining: typebox/libphonenumber vendor sources into bundle + 8 upstream suites green + true provider/Space/approval/budget acceptance + Windows/pinned Node",
    },
  };
}

// Dispatch face in the converged sidecar shape. Guard order is
// deliberate: space, state-write, delegation, credential, bypass,
// cross-Space and approval guards all fire before the unwired
// refusal, so the negative surface is proven while agent.step is
// still not wired.
export function dispatchRuntime(
  request: RuntimeRequest,
  envelopeSpaceId?: string,
): Record<string, unknown> {
  const spaceId = request?.space_id;
  const op = request?.method;
  const payload = request?.params;
  if (typeof spaceId !== "string" || spaceId.length === 0) {
    fail("space_missing", "runtime.agent requires a non-empty space_id");
  }
  // Final Space layer for this method: signed envelope space must
  // match params space exactly (same rule as computer.recovery etc).
  if (!envelopeSpaceId || envelopeSpaceId !== spaceId) {
    fail("space_mismatch", "envelope space does not match params space");
  }
  if (typeof op !== "string" || op.length === 0) {
    fail("op_missing", "runtime.agent requires an op");
  }
  if (RUNTIME_STATE_WRITE_OPS.has(op)) {
    fail(
      "state_write_forbidden",
      `state-write op ${op} is not in the dual-engine contract; state truth is Python`,
    );
  }
  if (RUNTIME_DELEGATION_OPS.has(op)) {
    fail(
      "orchestrator_python",
      `delegation op ${op} belongs to the Python orchestrator, not the sidecar`,
    );
  }
  if (!isRecord(payload)) {
    fail("payload_invalid", "runtime payload must be an object");
  }
  scanForbidden(payload, "$");
  // Cross-Space smuggling: any space claim inside the payload
  // (nested included) must equal the envelope/params space exactly.
  scanClaims(payload, spaceId);
  const run = payload["run"];
  if (run !== undefined) {
    if (!isRecord(run)) fail("payload_invalid", "payload.run must be an object");
    if (run["space_id"] !== undefined && run["space_id"] !== spaceId) {
      fail("cross_space", "payload.run space does not match run space");
    }
    for (const field of ["bot_id", "run_id"]) {
      if (
        run[field] !== undefined &&
        payload[field] !== undefined &&
        run[field] !== payload[field]
      ) {
        fail("run_mismatch", `payload.run ${field} does not match payload`);
      }
    }
  }
  const category = payload["category"];
  if (category !== undefined
      && (typeof category !== "string" || category.length === 0)) {
    fail("payload_invalid", "category must be a non-empty string");
  }
  // Case variants of a sensitive category are still sensitive.
  if (typeof category === "string"
      && RUNTIME_SENSITIVE_CATEGORIES.has(category.toLowerCase())) {
    const approvalId = payload["approval_id"];
    if (typeof approvalId !== "string" || approvalId.length === 0) {
      fail(
        "approval_required",
        `sensitive category ${category} needs a prior approval decision`,
      );
    }
    const approver = payload["approver_id"];
    if (typeof approver !== "string" || approver.length === 0
        || approver === payload["bot_id"]) {
      fail("self_approve_forbidden", "a bot cannot approve its own sensitive action");
    }
  }
  if (op !== RUNTIME_CAPABILITY) {
    fail("op_unknown", `runtime op not in contract: ${op}`, 404);
  }
  if (!RUNTIME_WIRED) {
    fail(
      "runtime_not_wired",
      "agent.step is registered as contract only and not wired; refusing instead of faking execution",
      503,
    );
  }
  // Unreachable while RUNTIME_WIRED is false. Wiring the vendored
  // agent-core replaces this refusal; it must keep every guard above.
  return fail("runtime_not_wired", "agent.step execution face not installed", 503);
}
