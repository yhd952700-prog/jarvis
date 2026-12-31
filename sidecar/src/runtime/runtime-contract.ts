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
// Vendor state (residual slice A 2026-12-25 feasibility check):
// OpenClaw agent-core+llm-core+normalization-core + @openclaw/ai
// seam + typebox/libphonenumber-js sources are vendored in the
// app tree (src/integrations/openclaw/ts_runtime/vendor, MIT
// 66c4daa), upstream suites 52/56 green + 4 registered
// not-applicable, and the callback adapter face
// (agent-core-callbacks.ts) matches the agent-core injection
// shapes over the host reverse-callback proxy. The agent-loop
// import closure measures 739 files / 1.15 MiB (53 .ts + 686
// typebox .mjs); moving it into the sidecar payload is blocked
// by the registered payload gates, not by size: shape gate
// (exactly registered root files + src/**/*.ts), import gate
// (bare @openclaw/* and type-only @anthropic-ai/sdk/openai
// specifiers, .mjs targets, missing type targets), the
// node:async_hooks value import in tool-execution-context.ts
// (escape-builtin denylist), and server.ts reachability
// registration. Until that migration is done as its own
// acceptance slice (mechanical adaptation + gate registration,
// never a wholesale copy that breaks the zero-dependency
// contract), RUNTIME_WIRED stays false and every agent.step
// refuses. Detail: ts_runtime/README.md residual slice A.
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

// Canonical field-name matching (slice C audit 2026-12-25):
// NFKC, lowercase, zero-width/format chars and separators
// removed, so api-key / skipApproval / spaceId / credentialRef
// hit the same guard as the canonical spelling. Iterative walk
// with depth/node caps: recursive scans crashed RangeError on
// deep/cyclic payloads instead of refusing typed.
function canonicalKey(key: string): string {
  return key
    .normalize("NFKC")
    .toLowerCase()
    .replace(/[\u00ad\u180e\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]/g, "")
    .replace(/[_\-. \t\r\n]/g, "");
}

function canonicalSet(keys: ReadonlySet<string>): ReadonlySet<string> {
  return new Set([...keys].map(canonicalKey));
}

const SECRET_KEYS_CANONICAL = canonicalSet(SECRET_KEYS);
const BYPASS_KEYS_CANONICAL = canonicalSet(BYPASS_KEYS);
const SPACE_CLAIM_CANONICAL = canonicalSet(
  new Set(["space_id", "delegate_space_id", "target_space_id"]),
);
const CREDENTIAL_REF_CANONICAL = canonicalKey("credential_ref");
const MAX_SCAN_DEPTH = 100;
const MAX_SCAN_NODES = 100_000;

function* walkFields(
  value: unknown,
): Generator<[string, unknown], void, undefined> {
  const stack: Array<[unknown, number]> = [[value, 0]];
  let nodes = 0;
  while (stack.length > 0) {
    const [current, depth] = stack.pop() as [unknown, number];
    nodes += 1;
    if (nodes > MAX_SCAN_NODES || depth > MAX_SCAN_DEPTH) {
      fail("payload_too_large", "payload structure exceeds the host scan cap");
    }
    if (Array.isArray(current)) {
      for (const entry of current) stack.push([entry, depth + 1]);
    } else if (isRecord(current)) {
      for (const [key, entry] of Object.entries(current)) {
        yield [canonicalKey(key), entry];
        stack.push([entry, depth + 1]);
      }
    }
  }
}

// Nested scan: plaintext credential fields and approval-bypass flags
// are refused anywhere in the payload. Messages never echo values.
function scanForbidden(value: unknown, _path: string): void {
  for (const [canonical, entry] of walkFields(value)) {
    if (SECRET_KEYS_CANONICAL.has(canonical)) {
      fail(
        "plaintext_credential",
        "plaintext credential field in payload; vault:// references only",
      );
    }
    if (BYPASS_KEYS_CANONICAL.has(canonical) && entry) {
      fail("approval_bypass", "approval bypass field in payload");
    }
  }
}

// Recursive claim scans (slice B audit): nested space claims and
// nested credential_ref shapes fail closed like top-level ones.
function scanClaims(value: unknown, spaceId: string): void {
  for (const [canonical, entry] of walkFields(value)) {
    if (SPACE_CLAIM_CANONICAL.has(canonical) && entry !== undefined
        && entry !== null && entry !== spaceId) {
      fail("cross_space", "payload space claim does not match run space");
    }
    if (canonical === CREDENTIAL_REF_CANONICAL && entry !== undefined
        && entry !== null
        && (typeof entry !== "string" || !CREDENTIAL_REF.test(entry))) {
      fail("credential_ref_invalid", "credential_ref must be a vault:// reference");
    }
  }
}

// Canonical tool category: NFKC, format chars removed, trimmed,
// lowercased, hyphen/space separators folded to "_" -- padded,
// hyphenated and fullwidth sensitive spellings stay sensitive.
function normalizeCategory(value: unknown): string | null {
  if (typeof value !== "string") return null;
  const text = value
    .normalize("NFKC")
    .replace(/[\u00ad\u180e\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]/g, "")
    .trim()
    .toLowerCase()
    .replace(/[\s\-]+/g, "_")
    .replace(/^_+|_+$/g, "");
  return text.length > 0 ? text : null;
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
      prepared_in: "src/integrations/openclaw/ts_runtime/vendor (app tree, not sidecar payload)",
      dependencies: ["typebox@1.4.5", "libphonenumber-js@1.13.17"],
      blocked_on:
        "host reverse-callback IPC + agent-core callback adapter landed (host-callback.ts, agent-core-callbacks.ts StreamFn/CompleteSimpleFn/AgentTool shapes, src/dual_engine/host_callback.py); upstream suites 52/56 + 4 registered not-applicable; remaining: agent-core+deps closure into sidecar payload (measured blockers: .mjs typebox closure vs src/**/*.ts shape gate, bare @openclaw/* + type-only sdk specifiers vs zero-dependency import gate, node:async_hooks value import vs escape-builtin denylist, reachability registration), host tool.execute + tool-call model face, resident-provider true stream (Hughes connects), Windows real machine, CI full tree",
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
  const normalized = normalizeCategory(category);
  if (category !== undefined && normalized === null) {
    fail("payload_invalid", "category must be a non-empty string");
  }
  // Spelling variants of a sensitive category are still sensitive.
  if (normalized !== null
      && RUNTIME_SENSITIVE_CATEGORIES.has(normalized)) {
    const approvalId = payload["approval_id"];
    if (typeof approvalId !== "string" || approvalId.trim().length === 0) {
      fail(
        "approval_required",
        `sensitive category ${category} needs a prior approval decision`,
      );
    }
    // Without a bot identity the approver cannot be proven
    // not-the-bot; padded approver spellings are the bot too.
    const botId = payload["bot_id"];
    const approver = payload["approver_id"];
    if (typeof botId !== "string" || botId.trim().length === 0
        || typeof approver !== "string" || approver.trim().length === 0
        || approver.trim() === botId.trim()) {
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
