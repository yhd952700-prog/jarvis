// Callback value judgement core: deterministic
// boundary verdict behind
// src/common/callback_value.py -- platform
// epoch seconds (finite, 0..2100-01-01,
// bool is never an epoch; garbage reads 0),
// HTTP status codes (true integers
// 100..599, bool/string never a status),
// delivered verdict (only 2xx delivered,
// 3xx never impersonates delivery).
// Former Python verdicts deleted; this
// core is ONE authority. Python keeps
// probes only (kind plus float() repr /
// integer string; ids, labels, message
// text, approval ids, Telegram secret and
// webhook URLs never cross -- their
// shaping stays local, secret especially).
// Core unavailable reads fail closed
// (epoch 0, status None, not delivered).
// Production callers: inbound webhook
// normalisation + outbound delivery store.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CallbackValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "CallbackValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new CallbackValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "callback value facts carry no verdict");
}
const KINDS = new Set(["none", "bool_true", "bool_false",
  "str", "invalid", "value"]);
function numFact(f: Facts): { kind: string; n: number | null } {
  const o = asObj(f["value"]);
  const kind = o["kind"];
  if (typeof kind !== "string" || !KINDS.has(kind)) {
    return invalid();
  }
  if (kind !== "value") return { kind, n: null };
  const raw = o["value"];
  if (typeof raw !== "string" ||
      !/^-?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$|^-?inf$|^nan$/
        .test(raw)) {
    return invalid();
  }
  return { kind, n: Number(raw) };
}
const MAX_EPOCH = 4102444800;
function epoch(f: Facts): string {
  const { kind, n } = numFact(f);
  if (kind !== "value" || n === null ||
      !Number.isFinite(n) || n < 0 || n > MAX_EPOCH) {
    return "0";
  }
  return String(n);
}
function statusCode(f: Facts): number | null {
  const o = asObj(f["value"]);
  const kind = o["kind"];
  if (kind !== "int" && kind !== "other") return invalid();
  if (kind !== "int") return null;
  const raw = o["value"];
  if (typeof raw !== "string" || !/^-?\d+$/.test(raw)) {
    return invalid();
  }
  const v = BigInt(raw);
  return v >= 100n && v <= 599n ? Number(v) : null;
}
function status(f: Facts): string | null {
  const v = statusCode(f);
  return v === null ? null : String(v);
}
function delivered(f: Facts): string | null {
  const v = statusCode(f);
  return v !== null && v >= 200 && v <= 299
    ? String(v) : null;
}

export interface CallbackValueRequest {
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
const METHODS = new Set(["epoch", "status", "delivered"]);
export function dispatchCallbackValue(
  request: CallbackValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.callback_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown callback value method: ${String(request.method)}`);
  }
  if (request.method === "epoch") {
    return { value: epoch(params) };
  }
  if (request.method === "status") {
    return { value: status(params) };
  }
  return { value: delivered(params) };
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as CallbackValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchCallbackValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
