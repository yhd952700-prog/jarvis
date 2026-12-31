// Sidecar side of the OpenClaw reverse-callback IPC (ruling
// 2026-12-23, option (a) Python reverse-callback; option (b)
// sidecar resolving vault credentials rejected).
//
// The sidecar holds zero credentials and owns no truth: it only
// orchestrates the vendored OpenClaw agent loop and proposes
// actions via host.request frames. streamSimple/completeSimple and
// tool execute are callback proxies built here; the real provider
// call, Key resolution, approval decision, budget accounting and
// Space isolation all happen in the Python host
// (src/dual_engine/host_callback.py), which validates every frame
// fail-closed. Credentials never enter this process, its logs, or
// IPC plaintext: payloads are scanned for plaintext credential
// fields and approval-bypass flags before sending.
//
// This does not wire agent.step: it stays 503 runtime_not_wired
// (runtime-contract.ts) until the ruling acceptance is green.
// Zero third-party dependencies; erasable types only.

export const HOST_REQUEST_KINDS: ReadonlySet<string> = new Set([
  "model.stream",
  "tool.execute",
  "approval.check",
  "budget.check",
]);

const SECRET_KEYS: ReadonlySet<string> = new Set([
  "api_key", "apikey", "access_token", "refresh_token", "token",
  "password", "secret", "client_secret", "private_key",
  "authorization", "credential", "credentials", "key_value",
  "plaintext_key",
]);

const BYPASS_KEYS: ReadonlySet<string> = new Set([
  "auto_approve", "skip_approval", "bypass_approval",
  "approval_override", "pre_approved",
]);

const CREDENTIAL_REF = /^vault:\/\/[A-Za-z0-9][A-Za-z0-9._\-/]{0,127}$/;

// Canonical field-name matching (slice C audit 2026-12-25):
// NFKC (fullwidth -> ascii), lowercase, zero-width/format chars
// and separators removed, so api-key / " API_KEY " / skipApproval
// / spaceId / credentialRef hit the same guard as the canonical
// spelling instead of smuggling past exact-string checks.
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
const EMPLOYEE_CLAIM_CANONICAL = canonicalSet(
  new Set(["employee_id", "bot_id"]),
);
const CREDENTIAL_REF_CANONICAL = canonicalKey("credential_ref");

// Scan bounds: recursive scans crashed with RangeError on
// deep/cyclic payloads; iterative walk with caps refuses
// oversized structures typed and fail-closed.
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
      throw new HostCallbackError(
        "payload_too_large",
        "payload structure exceeds the host scan cap",
      );
    }
    if (Array.isArray(current)) {
      for (const entry of current) stack.push([entry, depth + 1]);
    } else if (typeof current === "object" && current !== null) {
      for (const [key, entry] of Object.entries(
        current as Record<string, unknown>,
      )) {
        yield [canonicalKey(key), entry];
        stack.push([entry, depth + 1]);
      }
    }
  }
}

export class HostCallbackError extends Error {
  reason: string;
  constructor(reason: string, message: string) {
    super(message);
    this.name = "HostCallbackError";
    this.reason = reason;
  }
}

function scanForbidden(value: unknown, _path: string): void {
  for (const [canonical, entry] of walkFields(value)) {
    if (SECRET_KEYS_CANONICAL.has(canonical)) {
      throw new HostCallbackError(
        "plaintext_credential",
        "plaintext credential field in payload; credentials never enter the sidecar",
      );
    }
    if (BYPASS_KEYS_CANONICAL.has(canonical) && entry) {
      throw new HostCallbackError(
        "approval_bypass",
        "approval bypass field in payload",
      );
    }
  }
}

// Recursive claim scans (slice B audit 2026-12-24; employee
// claims + spelling variants slice C): nested run/args
// space/employee claims and nested credential_ref shapes are
// claims too; top-level-only checks let them smuggle past.
function scanClaims(value: unknown, spaceId: string, employeeId: string): void {
  for (const [canonical, entry] of walkFields(value)) {
    if (SPACE_CLAIM_CANONICAL.has(canonical) && entry !== undefined
        && entry !== null && entry !== spaceId) {
      throw new HostCallbackError(
        "cross_space", "payload space claim does not match run space");
    }
    if (EMPLOYEE_CLAIM_CANONICAL.has(canonical) && entry !== undefined
        && entry !== null && entry !== employeeId) {
      throw new HostCallbackError(
        "employee_mismatch",
        "payload employee claim does not match run employee");
    }
    if (canonical === CREDENTIAL_REF_CANONICAL && entry !== undefined
        && entry !== null
        && (typeof entry !== "string" || !CREDENTIAL_REF.test(entry))) {
      throw new HostCallbackError(
        "credential_ref_invalid", "credential_ref must be a vault:// reference");
    }
  }
}

export interface HostRequestFrame {
  type: "host.request";
  id: string;
  kind: string;
  space_id: string;
  employee_id: string;
  payload: Record<string, unknown>;
}

export interface HostResponseFrame {
  type: "host.response";
  id: string;
  ok: boolean;
  result?: unknown;
  error?: { reason: string; message: string };
}

// Transport is injected by the sidecar server wiring (the one
// converged IPC); this module creates no second transport.
export type HostTransport = (
  frame: HostRequestFrame,
) => Promise<HostResponseFrame>;

let sequence = 0;

export interface HostCallbackOptions {
  // Opt-in transport timeout (slice C): a hung transport
  // otherwise leaves the request pending forever. No default:
  // model.stream is legitimately long, so the caller that knows
  // the budget sets it. Late responses are ignored.
  timeoutMs?: number;
}

export class HostCallbackClient {
  private readonly spaceId: string;
  private readonly employeeId: string;
  private readonly transport: HostTransport;
  private readonly timeoutMs: number | undefined;

  constructor(
    spaceId: string,
    employeeId: string,
    transport: HostTransport,
    options: HostCallbackOptions = {},
  ) {
    const validId = (v: unknown): v is string =>
      typeof v === "string" && v.trim().length > 0 && v === v.trim()
      && v.length <= 128;
    if (!validId(spaceId) || !validId(employeeId)) {
      throw new HostCallbackError(
        "space_missing",
        "host callback client requires space_id and employee_id",
      );
    }
    if (options.timeoutMs !== undefined
        && !(Number.isFinite(options.timeoutMs) && options.timeoutMs > 0)) {
      throw new HostCallbackError(
        "payload_invalid", "timeoutMs must be a positive number");
    }
    this.spaceId = spaceId;
    this.employeeId = employeeId;
    this.transport = transport;
    this.timeoutMs = options.timeoutMs;
  }

  async request(
    kind: string,
    payload: Record<string, unknown>,
  ): Promise<unknown> {
    if (!HOST_REQUEST_KINDS.has(kind)) {
      throw new HostCallbackError(
        "kind_unknown",
        "host.request kind not in contract",
      );
    }
    if (typeof payload !== "object" || payload === null
        || Array.isArray(payload)) {
      throw new HostCallbackError(
        "payload_invalid", "host.request payload must be an object");
    }
    // Snapshot before scanning (slice C): caller mutation while
    // the transport is in flight must not change what was
    // scanned (mutate-after-scan TOCTOU sent payment + api_key
    // + foreign space in the probe).
    let snapshot: Record<string, unknown>;
    try {
      snapshot = structuredClone(payload);
    } catch (error) {
      // Deep structures overflow the clone stack; uncloneable
      // values (functions) are invalid. Both refuse typed.
      throw new HostCallbackError(
        error instanceof RangeError ? "payload_too_large" : "payload_invalid",
        "host.request payload is not cloneable");
    }
    scanForbidden(snapshot, "$");
    scanClaims(snapshot, this.spaceId, this.employeeId);
    if (kind === "tool.execute") {
      const category = snapshot["category"];
      if (typeof category !== "string" || category.trim().length === 0) {
        throw new HostCallbackError(
          "category_invalid",
          "tool.execute requires a non-empty category",
        );
      }
    }
    sequence += 1;
    const frame: HostRequestFrame = {
      type: "host.request",
      id: `hc-${sequence}`,
      kind,
      space_id: this.spaceId,
      employee_id: this.employeeId,
      payload: snapshot,
    };
    let response: HostResponseFrame;
    if (this.timeoutMs === undefined) {
      response = await this.transport(frame);
    } else {
      let timer: ReturnType<typeof setTimeout> | undefined;
      try {
        response = await Promise.race([
          this.transport(frame),
          new Promise<never>((_resolve, reject) => {
            timer = setTimeout(() => reject(new HostCallbackError(
              "transport_timeout", "host transport timed out")),
              this.timeoutMs);
          }),
        ]);
      } finally {
        clearTimeout(timer);
      }
    }
    if (
      !response ||
      response.type !== "host.response" ||
      response.id !== frame.id
    ) {
      throw new HostCallbackError(
        "response_mismatch",
        "host.response does not match host.request id",
      );
    }
    // Literal true only (slice C): a truthy verdict ("false", 1)
    // is not a success, mirroring the Python gate rule.
    if (response.ok !== true) {
      if (response.ok !== false) {
        throw new HostCallbackError(
          "response_mismatch",
          "host.response ok must be a literal boolean",
        );
      }
      const reason = typeof response.error?.reason === "string"
        ? response.error.reason.slice(0, 128) : "host_refused";
      const message = typeof response.error?.message === "string"
        ? response.error.message.slice(0, 512) : "host refused request";
      throw new HostCallbackError(reason, message);
    }
    // Response face: a result carrying plaintext credential
    // fields must never enter the sidecar, even from the host.
    scanForbidden(response.result, "$result");
    scanClaims(response.result, this.spaceId, this.employeeId);
    return response.result;
  }

  // streamSimple/completeSimple proxy face for the vendored
  // agent-core: the model call itself runs in Python.
  streamSimple(payload: Record<string, unknown>): Promise<unknown> {
    return this.request("model.stream", payload);
  }

  executeTool(payload: Record<string, unknown>): Promise<unknown> {
    return this.request("tool.execute", payload);
  }

  checkApproval(payload: Record<string, unknown>): Promise<unknown> {
    return this.request("approval.check", payload);
  }

  checkBudget(payload: Record<string, unknown>): Promise<unknown> {
    return this.request("budget.check", payload);
  }
}
