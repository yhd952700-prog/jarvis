// Size value judgement core: deterministic
// boundary verdict behind
// src/common/size_value.py -- a usable size is
// a finite integer within [low, high] (default
// ceiling 2^63-1), bool/None/malformed never a
// size. The traps: max(0, int(-1)) turning a
// negative body limit into 0 = "unlimited"
// (fail-open), NaN caps whose comparisons are
// all False so eviction never runs, inf
// crashing int(), zero entry cap spinning an
// eviction loop. Former Python judgement
// deleted; this core is ONE authority (limit
// caps delegate here through size_value).
// Python keeps probes only (value kind plus
// float() repr string; bounds/default as exact
// integer decimal strings, so the 2^63-1
// ceiling crosses IPC without double rounding;
// originals never cross). Comparisons against
// integer bounds are exact via BigInt floor/
// ceil. Core unavailable reads fail closed
// (None, or the caller's safe default), never
// fabricated. Production callers:
// ai/context_compression, backup/backup_manager,
// common/limit_value, computer/terminal/local,
// gateway/http_limits, gateway/main,
// model_gateway/prompt_cache, model_hub/weights,
// selfmod/sandbox.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SizeValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "SizeValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new SizeValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "size value facts carry no verdict");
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
// Exact integer bound/default fact:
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
// n < b (b integer) iff floor(n) < b;
// n > b iff ceil(n) > b. Exact for doubles.
function below(n: number, b: bigint): boolean {
  return BigInt(Math.floor(n)) < b;
}
function above(n: number, b: bigint): boolean {
  return BigInt(Math.ceil(n)) > b;
}
function verdict(method: string, f: Facts): string | null {
  const n = probed(f, "value");
  const low = intFact(f, "low");
  const high = intFact(f, "high");
  if (method === "clamped") {
    if (n === null) return intFact(f, "default").toString();
    const t = BigInt(Math.trunc(n));
    const c = t > high ? high : t;
    return (c < low ? low : c).toString();
  }
  if (n !== null && !below(n, low) && !above(n, high)) {
    return BigInt(Math.trunc(n)).toString();
  }
  if (method === "bounded") return null;
  return intFact(f, "default").toString();
}

export interface SizeValueRequest {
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
const METHODS = new Set(["bounded", "or_default", "clamped"]);
export function dispatchSizeValue(
  request: SizeValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.size_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown size value method: ${String(request.method)}`);
  }
  return { size: verdict(request.method, params) };
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as SizeValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchSizeValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
