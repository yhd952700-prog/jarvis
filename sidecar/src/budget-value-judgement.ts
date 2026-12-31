// Budget value judgement core: deterministic
// numeric boundary verdict behind
// src/common/budget_value.py -- optional
// count limit (None/"" unlimited, else
// strict integer 0..maximum), optional
// cost limit (finite 0..1e9, round-half-
// even 6dp), warn ratio strictly inside
// (0,1), release grant numbers (strict
// numbers only: cost 0..1e9, calls/tokens
// integer caps, hours 0<..720, grant must
// grant something), and stored release
// extra sums (each extra finite
// non-negative, capped per row and in
// total). Bool/NaN/Inf/huge/junk never
// pass and never read unlimited. Former
// Python numeric verdicts deleted; this
// core is ONE authority. Python keeps
// probes only (kind plus int/float repr;
// period/task-id/reason text shapes stay
// local). Core unavailable fails closed:
// write faces raise, stored extras zero.
// Production caller: src/ai/budget.py
// employee/task spend gates ($5/day,
// $1/task defaults unchanged).
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class BudgetValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "BudgetValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new BudgetValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "budget value facts carry no verdict");
}
const KINDS = new Set(["none", "empty", "bool", "str",
  "int", "float", "other", "invalid"]);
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
const MAX_COST = 1e9;
const MAX_CALLS = 1000000000n;
const MAX_TOKENS = 1000000000000n;
const MAX_HOURS = 720;
function round6(x: number): number {
  // Python round(x, 6): round-half-even on the exact
  // binary value, nearest double to the decimal result.
  if (x === 0) return 0;
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, x);
  const bits = view.getBigUint64(0);
  const exp = Number((bits >> 52n) & 0x7ffn);
  let mantissa = bits & ((1n << 52n) - 1n);
  let e: number;
  if (exp === 0) { e = -1074; } else {
    mantissa |= 1n << 52n; e = exp - 1075;
  }
  const num = mantissa * 1000000n;
  let q: bigint;
  if (e >= 0) { q = num << BigInt(e); } else {
    const denom = 1n << BigInt(-e);
    q = num / denom;
    const rem = num % denom;
    if (rem * 2n > denom || (rem * 2n === denom && q % 2n === 1n)) {
      q += 1n;
    }
  }
  const digits = q.toString().padStart(7, "0");
  return Number(digits.slice(0, -6) + "." + digits.slice(-6));
}
// Strict integer within [0, maximum]; null when the
// shape is garbage (bool, non-integer float, junk).
function countVerdict(f: Fact, maximum: bigint): bigint | null {
  if (f.kind === "float") {
    if (f.float === null || f.floatOverflow ||
        !Number.isFinite(f.float) ||
        f.float !== Math.trunc(f.float)) {
      return null;
    }
    const n = BigInt(f.float);
    return n < 0n || n > maximum ? null : n;
  }
  if (f.kind !== "int" && f.kind !== "str" &&
      f.kind !== "other") {
    return null;
  }
  if (f.intOverflow || f.int === null) return null;
  return f.int < 0n || f.int > maximum ? null : f.int;
}
function limitInt(f: Facts): Record<string, unknown> {
  const rawMax = f["maximum"];
  if (typeof rawMax !== "string" || !/^\d+$/.test(rawMax)) {
    return invalid();
  }
  const value = fact(asObj(f["value"]));
  if (value.kind === "none" || value.kind === "empty") {
    return { ok: true, value: null };
  }
  const n = countVerdict(value, BigInt(rawMax));
  if (n === null) return { ok: false, value: null };
  return { ok: true, value: String(n) };
}
function costVerdict(f: Fact): number | null {
  if (f.kind === "bool" || f.kind === "invalid" ||
      f.kind === "none" || f.kind === "empty") {
    return null;
  }
  if (f.floatOverflow || f.float === null ||
      !Number.isFinite(f.float) ||
      f.float < 0 || f.float > MAX_COST) {
    return null;
  }
  return round6(f.float);
}
function costLimit(f: Facts): Record<string, unknown> {
  const value = fact(asObj(f["value"]));
  if (value.kind === "none" || value.kind === "empty") {
    return { ok: true, value: null };
  }
  const n = costVerdict(value);
  if (n === null) return { ok: false, value: null };
  return { ok: true, value: String(n) };
}
function warnRatio(f: Facts): Record<string, unknown> {
  const value = fact(asObj(f["value"]));
  if (value.kind === "none" || value.kind === "empty") {
    return { ok: true, value: null };
  }
  if (value.kind !== "int" && value.kind !== "float" &&
      value.kind !== "str") {
    return { ok: false, value: null };
  }
  if (value.floatOverflow || value.float === null ||
      !(value.float > 0 && value.float < 1)) {
    return { ok: false, value: null };
  }
  return { ok: true, value: String(value.float) };
}
function strictNumber(f: Fact): boolean {
  return f.kind === "int" || f.kind === "float";
}
function release(f: Facts): Record<string, unknown> {
  const bad = { ok: false };
  const cost = fact(asObj(f["extra_cost"]));
  const calls = fact(asObj(f["extra_calls"]));
  const tokens = fact(asObj(f["extra_tokens"]));
  const hours = fact(asObj(f["hours"]));
  if (!strictNumber(cost) || !strictNumber(calls) ||
      !strictNumber(tokens) || !strictNumber(hours)) {
    return bad;
  }
  if (cost.floatOverflow || cost.float === null ||
      !Number.isFinite(cost.float) ||
      cost.float < 0 || cost.float > MAX_COST) {
    return bad;
  }
  const callCount = countVerdict(calls, MAX_CALLS);
  const tokenCount = countVerdict(tokens, MAX_TOKENS);
  if (callCount === null || tokenCount === null) return bad;
  if (hours.floatOverflow || hours.float === null ||
      !Number.isFinite(hours.float) ||
      !(hours.float > 0 && hours.float <= MAX_HOURS)) {
    return bad;
  }
  if (!(cost.float || callCount || tokenCount)) return bad;
  return {
    ok: true,
    extra_cost: String(round6(cost.float)),
    extra_calls: String(callCount),
    extra_tokens: String(tokenCount),
    hours: String(hours.float),
  };
}
function storedExtra(f: Facts): Record<string, unknown> {
  const rows = f["rows"];
  if (!Array.isArray(rows)) return invalid();
  const caps: Record<string, number> = {
    extra_calls: Number(MAX_CALLS),
    extra_tokens: Number(MAX_TOKENS),
    extra_cost: MAX_COST,
  };
  const totals: Record<string, number> = {
    extra_calls: 0, extra_tokens: 0, extra_cost: 0,
  };
  for (const row of rows) {
    const r = asObj(row);
    for (const key of Object.keys(totals)) {
      const value = fact(asObj(r[key]));
      if (value.kind === "bool" || value.kind === "invalid" ||
          value.kind === "none" || value.kind === "empty" ||
          value.floatOverflow || value.float === null ||
          !Number.isFinite(value.float) || value.float < 0) {
        continue;
      }
      totals[key] = Math.min(caps[key],
        totals[key] + Math.min(value.float, caps[key]));
    }
  }
  return {
    extra_calls: String(totals.extra_calls),
    extra_tokens: String(totals.extra_tokens),
    extra_cost: String(totals.extra_cost),
  };
}

export interface BudgetValueRequest {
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
const METHODS = new Set(["limit_int", "cost_limit",
  "warn_ratio", "release", "stored_extra"]);
export function dispatchBudgetValue(
  request: BudgetValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.budget_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown budget value method: ${String(request.method)}`);
  }
  if (request.method === "limit_int") return limitInt(params);
  if (request.method === "cost_limit") return costLimit(params);
  if (request.method === "warn_ratio") return warnRatio(params);
  if (request.method === "release") return release(params);
  return storedExtra(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as BudgetValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchBudgetValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
