// Cost value judgement core: deterministic
// numeric boundary verdict behind
// src/common/cost_value.py -- token count
// (strict true int 0..1e12; bool/float/
// string never a measured count),
// timestamp (finite epoch seconds in
// [0, 4102444800]), accumulated total
// (finite >= 0; NaN/Inf/negative never
// read within budget or free). Former
// Python numeric verdicts deleted; this
// core is ONE authority. Python keeps
// probes only (kind plus int/float repr;
// label/period/provider text shapes stay
// local, max_cost stays money.amount).
// Core unavailable reads None, fail
// closed. Production callers: twin
// CostManagers src/cost + src/sre/cost.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CostValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "CostValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new CostValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "cost value facts carry no verdict");
}
const KINDS = new Set(["none", "bool", "int", "float",
  "invalid"]);
interface Fact {
  kind: string;
  int: bigint | null;
  intOverflow: boolean;
  float: number | null;
  floatOverflow: boolean;
}
function fact(o: Facts): Fact {
  const kind = o["kind"];
  if (typeof kind !== "string" || !KINDS.has(kind)) {
    return invalid();
  }
  const rawInt = o["int"];
  const rawFloat = o["float"];
  let int: bigint | null = null;
  let intOverflow = false;
  if (rawInt === "overflow_pos" || rawInt === "overflow_neg") {
    intOverflow = true;
  } else if (typeof rawInt === "string" &&
      /^-?\d+$/.test(rawInt)) {
    int = BigInt(rawInt);
  } else if (rawInt !== null && rawInt !== undefined) {
    return invalid();
  }
  let float: number | null = null;
  let floatOverflow = false;
  if (rawFloat === "overflow") {
    floatOverflow = true;
  } else if (typeof rawFloat === "string" &&
      /^-?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$|^-?inf$|^nan$/
        .test(rawFloat)) {
    float = Number(rawFloat);
  } else if (rawFloat !== null && rawFloat !== undefined) {
    return invalid();
  }
  return { kind, int, intOverflow, float, floatOverflow };
}
const MAX_TOKENS = 1000000000000n;
const MAX_TIMESTAMP = 4102444800;
function tokens(f: Facts): Record<string, unknown> {
  const value = fact(asObj(f["value"]));
  if (value.kind !== "int" || value.intOverflow ||
      value.int === null || value.int < 0n ||
      value.int > MAX_TOKENS) {
    return { ok: false, value: null };
  }
  return { ok: true, value: String(value.int) };
}
function finiteFloat(value: Fact): number | null {
  if (value.kind !== "int" && value.kind !== "float") {
    return null;
  }
  if (value.floatOverflow || value.float === null ||
      !Number.isFinite(value.float)) {
    return null;
  }
  return value.float;
}
function timestamp(f: Facts): Record<string, unknown> {
  const n = finiteFloat(fact(asObj(f["value"])));
  if (n === null || n < 0 || n > MAX_TIMESTAMP) {
    return { ok: false, value: null };
  }
  return { ok: true, value: String(n) };
}
function total(f: Facts): Record<string, unknown> {
  const n = finiteFloat(fact(asObj(f["value"])));
  if (n === null || n < 0) {
    return { ok: false, value: null };
  }
  return { ok: true, value: String(n) };
}

export interface CostValueRequest {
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
const METHODS = new Set(["tokens", "timestamp", "total"]);
export function dispatchCostValue(
  request: CostValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.cost_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown cost value method: ${String(request.method)}`);
  }
  if (request.method === "tokens") return tokens(params);
  if (request.method === "timestamp") return timestamp(params);
  return total(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as CostValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchCostValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
