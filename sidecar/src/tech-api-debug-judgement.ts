// Api debug judgement core: deterministic
// verdicts behind src/tech_ops/api_debug.py
// -- SSRF gate order (space, method, scheme,
// embedded credentials, host, loopback bypass,
// allowlist, approval, resolved-address public
// gate), timeout clamp, body cap verdict,
// assertion verdicts and response-header keep
// verdict. Former Python judgement deleted;
// this core is ONE authority. Python keeps
// probes (URL parsing, loopback check,
// allowlist membership, DNS resolution,
// address classification, numeric conversion,
// equality/containment/path traversal); typed
// facts only cross IPC (codes, booleans,
// numbers). URL, host, headers, body and
// expected values never cross IPC; refusal
// method/host text is backfilled locally.
// Fail closed. Production caller: gateway
// tech_ops_api api-debug execute.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ApiDebugCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "ApiDebugCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new ApiDebugCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "api debug facts carry no verdict");
}
function bool(f: Facts, k: string): boolean {
  if (typeof f[k] !== "boolean") return invalid();
  return f[k] as boolean;
}
function num(f: Facts, k: string): number {
  if (typeof f[k] !== "number") return invalid();
  return f[k] as number;
}
function boolList(f: Facts, k: string): boolean[] {
  const v = f[k];
  if (!Array.isArray(v) ||
      v.some((x) => typeof x !== "boolean")) {
    return invalid();
  }
  return v as boolean[];
}
const MAX_TIMEOUT = 30;
const MAX_BODY_BYTES = 64 * 1024;

function requestGate(f: Facts): Record<string, unknown> {
  // Old order: space, then method. Split from
  // the target gate so malformed spec/url
  // probes keep the old error precedence.
  if (bool(f, "space_blank")) {
    return fail("space_required", "space_id 必填");
  }
  if (num(f, "method_code") < 0) {
    return fail("method_unsupported", "不支持的方法");
  }
  return { accepted: true };
}

function targetGate(f: Facts): Record<string, unknown> {
  // Scheme, embedded credentials, host,
  // loopback bypass, allowlist, approval.
  // DNS is probed by Python only when this
  // verdict asks for it.
  if (num(f, "scheme_code") < 0) {
    return fail("scheme_rejected", "只许 http/https URL");
  }
  if (bool(f, "has_credentials")) {
    return fail("credentials_rejected",
      "URL 不许内嵌凭据");
  }
  if (bool(f, "host_blank")) {
    return fail("host_missing", "URL 缺主机名");
  }
  if (bool(f, "is_loopback")) {
    return { needs_dns: false };
  }
  if (!bool(f, "in_allowlist")) {
    return fail("host_not_allowlisted",
      "目标主机不在白名单");
  }
  if (!bool(f, "approved")) {
    return fail("approval_required",
      "外发调试须先经审批");
  }
  return { needs_dns: true };
}

function addressGate(f: Facts): Record<string, unknown> {
  // Every resolved address must be public; an
  // empty resolution passed the old loop and
  // still passes. Timeout clamp is upper-only
  // (old min(value, 30)); NaN stays NaN.
  const globals = boolList(f, "addr_global");
  for (const isGlobal of globals) {
    if (!isGlobal) {
      return fail("non_public_address",
        "目标解析到非公网地址，已拒绝");
    }
  }
  const timeout = num(f, "timeout_s");
  return {
    timeout_s: Number.isNaN(timeout)
      ? timeout : Math.min(timeout, MAX_TIMEOUT),
  };
}

function resultGate(f: Facts): Record<string, unknown> {
  const bodyLen = num(f, "body_len");
  const cookieFlags = boolList(f, "header_is_set_cookie");
  const keep: number[] = [];
  for (let i = 0; i < cookieFlags.length; i++) {
    if (!cookieFlags[i]) keep.push(i);
  }
  return {
    body_truncated: bodyLen > MAX_BODY_BYTES,
    body_take: Math.min(bodyLen, MAX_BODY_BYTES),
    keep_header_indices: keep,
  };
}

function assertionGate(f: Facts): Record<string, unknown> {
  const assertions: Record<string, unknown>[] = [];
  if (bool(f, "has_status")) {
    assertions.push({
      kind_code: 0,
      passed: bool(f, "status_equal"),
    });
  }
  if (bool(f, "has_json_path")) {
    assertions.push({
      kind_code: 1,
      passed: bool(f, "json_found") &&
        bool(f, "json_equal"),
    });
  }
  if (bool(f, "has_body_contains")) {
    assertions.push({
      kind_code: 2,
      passed: bool(f, "body_contains"),
    });
  }
  return {
    assertions,
    assertions_passed:
      assertions.every((a) => a["passed"] === true),
  };
}

export interface ApiDebugRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}
function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const v = typeof claimed === "string" ? claimed.trim() : "";
  if (v && v !== envelope) {
    fail("space_mismatch",
      "payload space does not match envelope space");
  }
}
const METHODS = new Set([
  "request_gate", "target_gate", "address_gate",
  "result_gate", "assertion_gate",
]);
export function dispatchApiDebug(
  request: ApiDebugRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.api_debug_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown api debug method: ${String(request.method)}`);
  }
  if (request.method === "request_gate") {
    return requestGate(params);
  }
  if (request.method === "target_gate") {
    return targetGate(params);
  }
  if (request.method === "address_gate") {
    return addressGate(params);
  }
  if (request.method === "result_gate") {
    return resultGate(params);
  }
  return assertionGate(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as ApiDebugRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchApiDebug(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
