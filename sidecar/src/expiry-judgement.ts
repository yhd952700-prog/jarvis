// Expiry judgement core: deterministic
// expiry verdicts behind
// src/common/expiry.py -- stored / external
// expiry fields are untrusted: NaN compares
// false forever, inf likewise, exp=0 was
// skipped as falsy, ISO string compares
// misread +08:00 offsets and malformed
// strings, naive vs aware subtraction
// crashed. Malformed always reads expired
// (fail closed), never permanent.
// Former Python judgement deleted; this
// core is ONE authority. Python keeps
// probes only (value kind, float() probe to
// a decimal string, ISO parse probe to
// exact epoch microseconds); raw values
// never cross IPC. An unavailable core is
// read by the caller as expired / invalid
// (fail closed). Production callers:
// approvals, tokens, pairing codes,
// leases, cache, JWT exp/nbf.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ExpiryCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "ExpiryCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new ExpiryCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "expiry facts carry no verdict");
}

// Decimal-string float facts probed in
// Python (repr round-trips IEEE754 exactly);
// anything else carries no verdict.
function asFloat(v: unknown): number {
  if (typeof v !== "string" ||
      !/^-?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$/.test(v)) {
    return invalid();
  }
  const n = Number(v);
  if (!Number.isFinite(n)) return invalid();
  return n;
}
function asMicros(v: unknown): bigint {
  if (typeof v !== "string" || !/^-?\d+$/.test(v)) {
    return invalid();
  }
  return BigInt(v);
}
const STATES = new Set(["unset", "invalid", "finite"]);

function stateOf(f: Facts): string {
  const s = f["state"];
  if (typeof s !== "string" || !STATES.has(s)) {
    return invalid();
  }
  return s;
}

function finiteGate(f: Facts): Record<string, unknown> {
  const state = stateOf(f);
  if (state !== "finite") return { epoch: null };
  // Echo the probed finite epoch verbatim so
  // the caller returns the exact float.
  asFloat(f["epoch"]);
  return { epoch: f["epoch"] };
}

function epochExpiredGate(
  f: Facts,
): Record<string, unknown> {
  const state = stateOf(f);
  if (state === "unset") return { expired: false };
  if (state === "invalid") return { expired: true };
  return { expired: asFloat(f["epoch"]) <= asFloat(f["now"]) };
}

function notYetGate(f: Facts): Record<string, unknown> {
  const state = stateOf(f);
  if (state === "unset") return { not_yet: false };
  if (state === "invalid") return { not_yet: true };
  const at = asFloat(f["now"]) + asFloat(f["leeway"]);
  return { not_yet: at < asFloat(f["epoch"]) };
}

const ISO_STATES = new Set(
  ["unset", "invalid", "naive", "aware"]);

function isoExpiredGate(
  f: Facts,
): Record<string, unknown> {
  const s = f["state"];
  if (typeof s !== "string" || !ISO_STATES.has(s)) {
    return invalid();
  }
  if (s === "unset") return { expired: false };
  if (s !== "aware") return { expired: true };
  return {
    expired: asMicros(f["epoch_micros"]) <=
      asMicros(f["now_micros"]),
  };
}

export interface ExpiryRequest {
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
const METHODS = new Map<string,
  (f: Facts) => Record<string, unknown>>([
  ["finite", finiteGate],
  ["epoch_expired", epochExpiredGate],
  ["not_yet_valid", notYetGate],
  ["iso_expired", isoExpiredGate],
]);
export function dispatchExpiry(
  request: ExpiryRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.expiry_space_id);
  const gate = typeof request.method === "string"
    ? METHODS.get(request.method) : undefined;
  if (!gate) {
    return fail("unknown_method",
      `unknown expiry method: ${String(request.method)}`);
  }
  return gate(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as ExpiryRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchExpiry(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
