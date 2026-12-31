// Price value judgement core: deterministic
// boundary verdict behind
// src/common/price_value.py -- token price
// (strict numeric, finite, >= 0; bool,
// strings and garbage are unknown, never
// 0, never NaN) and model price per 1m
// tokens (input/output dimensions separate;
// a dimension in both per-1m and per-1k
// form counts once, per-1m wins, never
// summed; any present known key with an
// invalid value makes the whole price
// unknown; legacy per_1k/cost_per_1k first
// present wins). Former Python verdicts
// deleted; this core is ONE authority.
// Python keeps probes only (kind plus
// float() repr; provider names never
// cross -- flat-price table lookup stays
// local). Core unavailable reads fail
// closed (unknown price None).
// Production callers: distill channel
// price + model hub pricing normalisation.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class PriceValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "PriceValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new PriceValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "price value facts carry no verdict");
}
const KINDS = new Set(["none", "bool_true", "bool_false",
  "str", "invalid", "value"]);
function numFact(o: Facts): { kind: string; n: number | null } {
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
function priceOf(o: Facts): number | null {
  const { kind, n } = numFact(o);
  if (kind !== "value" || n === null ||
      !Number.isFinite(n) || n < 0) {
    return null;
  }
  return n;
}
function token(f: Facts): string | null {
  const v = priceOf(asObj(f["value"]));
  return v === null ? null : String(v);
}
function per1m(f: Facts): string | null {
  if (f["pricing_kind"] === "invalid") return null;
  if (f["pricing_kind"] !== "dict") return invalid();
  const fields = asObj(f["fields"]);
  let total = 0;
  let found = false;
  for (const dim of ["input", "output"]) {
    const perM = asObj(fields[`${dim}_per_1m`]);
    const perK = asObj(fields[`${dim}_per_1k`]);
    for (const raw of [perM, perK]) {
      if (raw["kind"] !== "none" && priceOf(raw) === null) {
        return null;
      }
    }
    if (perM["kind"] !== "none") {
      total += priceOf(perM) as number;
      found = true;
    } else if (perK["kind"] !== "none") {
      total += (priceOf(perK) as number) * 1000;
      found = true;
    }
  }
  for (const key of ["per_1k", "cost_per_1k"]) {
    const raw = asObj(fields[key]);
    if (raw["kind"] !== "none") {
      const v = priceOf(raw);
      if (v === null) return null;
      if (!found) {
        total += v * 1000;
        found = true;
      }
      break;
    }
  }
  return found && Number.isFinite(total)
    ? String(total) : null;
}

export interface PriceValueRequest {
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
const METHODS = new Set(["token", "per_1m"]);
export function dispatchPriceValue(
  request: PriceValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.price_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown price value method: ${String(request.method)}`);
  }
  if (request.method === "token") {
    return { value: token(params) };
  }
  return { value: per1m(params) };
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as PriceValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchPriceValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
