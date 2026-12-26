// Count value judgement core: deterministic
// boundary verdict behind
// src/common/count_value.py -- a usable count
// is a finite, non-negative integer, never
// bool; anything else lands on the caller's
// default, and a count above the SQLite
// INTEGER ceiling clamps to it. The traps:
// bare int(value or 0) letting negative
// token/task counts poison totals and success
// rates, True counting as 1, inf raising
// OverflowError from a malformed provider or
// checkpoint payload. Former Python judgement
// deleted; this core is ONE authority.
// Python keeps probes only (value kind plus
// float() repr string; default as exact
// integer decimal string, so the 2^63-1
// ceiling crosses IPC without double
// rounding; originals never cross). Core
// unavailable reads fail closed (the caller's
// safe default), never fabricated.
// Production callers: ai/employee,
// ai/evidence_chain, ai/opportunity_radar,
// ai/providers, ai/usage_meter, gateway/a3m.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CountValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "CountValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new CountValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "count value facts carry no verdict");
}
const KINDS = new Set(["none", "bool", "invalid", "value"]);
// Probed float fact: {kind, value}; finite number
// or null when kind is not a usable value.
function probed(f: Facts, key: string): number | null {
  const o = asObj(f[key]);
  const kind = o["kind"];
  if (typeof kind !== "string" || !KINDS.has(kind)) {
    return invalid();
  }
  if (kind !== "value") return null;
  const raw = o["value"];
  if (typeof raw !== "string" || raw.trim() === "") {
    return invalid();
  }
  const n = Number(raw);
  return Number.isFinite(n) ? n : null;
}
// Exact integer default fact:
// {kind: "int", value: "<decimal>"}.
function intFact(f: Facts, key: string): bigint {
  const o = asObj(f[key]);
  const raw = o["value"];
  if (o["kind"] !== "int" || typeof raw !== "string" ||
      !/^-?\d+$/.test(raw)) {
    return invalid();
  }
  return BigInt(raw);
}
const MAX_COUNT = 9223372036854775807n;
function verdict(f: Facts): string {
  const n = probed(f, "value");
  const fallback = intFact(f, "default");
  if (n === null || n < 0) return fallback.toString();
  const t = BigInt(Math.trunc(n));
  return (t > MAX_COUNT ? MAX_COUNT : t).toString();
}

export interface CountValueRequest {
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
const METHODS = new Set(["nonneg_int"]);
export function dispatchCountValue(
  request: CountValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.count_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown count value method: ${String(request.method)}`);
  }
  return { count: verdict(params) };
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as CountValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchCountValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
