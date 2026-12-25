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
const SPACE_CLAIM_FIELDS: ReadonlySet<string> = new Set([
  "space_id", "delegate_space_id", "target_space_id",
]);

export class HostCallbackError extends Error {
  reason: string;
  constructor(reason: string, message: string) {
    super(message);
    this.name = "HostCallbackError";
    this.reason = reason;
  }
}

function scanForbidden(value: unknown, path: string): void {
  if (Array.isArray(value)) {
    value.forEach((item, index) => scanForbidden(item, `${path}[${index}]`));
    return;
  }
  if (typeof value !== "object" || value === null) return;
  for (const [key, entry] of Object.entries(value as Record<string, unknown>)) {
    const lowered = key.toLowerCase();
    if (SECRET_KEYS.has(lowered)) {
      throw new HostCallbackError(
        "plaintext_credential",
        `plaintext credential field at ${path}.${key}; credentials never enter the sidecar`,
      );
    }
    if (BYPASS_KEYS.has(lowered) && entry) {
      throw new HostCallbackError(
        "approval_bypass",
        `approval bypass field at ${path}.${key}`,
      );
    }
    scanForbidden(entry, `${path}.${key}`);
  }
}

// Recursive claim scans (slice B audit 2026-12-24): nested
// run/args space claims and nested credential_ref shapes are
// claims too; top-level-only checks let them smuggle past.
function scanClaims(value: unknown, spaceId: string): void {
  if (Array.isArray(value)) {
    value.forEach((item) => scanClaims(item, spaceId));
    return;
  }
  if (typeof value !== "object" || value === null) return;
  for (const [key, entry] of Object.entries(value as Record<string, unknown>)) {
    if (SPACE_CLAIM_FIELDS.has(key) && entry !== undefined && entry !== null
        && entry !== spaceId) {
      throw new HostCallbackError(
        "cross_space", `payload ${key} does not match run space`);
    }
    if (key === "credential_ref" && entry !== undefined && entry !== null
        && (typeof entry !== "string" || !CREDENTIAL_REF.test(entry))) {
      throw new HostCallbackError(
        "credential_ref_invalid", "credential_ref must be a vault:// reference");
    }
    scanClaims(entry, spaceId);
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

export class HostCallbackClient {
  private readonly spaceId: string;
  private readonly employeeId: string;
  private readonly transport: HostTransport;

  constructor(spaceId: string, employeeId: string, transport: HostTransport) {
    if (!spaceId || !employeeId) {
      throw new HostCallbackError(
        "space_missing",
        "host callback client requires space_id and employee_id",
      );
    }
    this.spaceId = spaceId;
    this.employeeId = employeeId;
    this.transport = transport;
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
    scanForbidden(payload, "$");
    scanClaims(payload, this.spaceId);
    if (kind === "tool.execute") {
      const category = payload["category"];
      if (typeof category !== "string" || category.length === 0) {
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
      payload,
    };
    const response = await this.transport(frame);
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
    if (!response.ok) {
      const reason = response.error?.reason ?? "host_refused";
      const message = response.error?.message ?? "host refused request";
      throw new HostCallbackError(reason, message);
    }
    // Response face: a result carrying plaintext credential
    // fields must never enter the sidecar, even from the host.
    scanForbidden(response.result, "$result");
    scanClaims(response.result, this.spaceId);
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
