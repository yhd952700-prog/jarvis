// Circuit value judgement core: deterministic
// numeric boundary verdict behind
// src/common/circuit_value.py -- threshold
// (strict true int 1..1000), reset_timeout
// (finite (0,86400] seconds), count (read
// clean: garbage/negative/bool reads 0,
// capped 1e12), restore_count (strict int
// 0..1e12), epoch (finite >= 0), moment
// (garbage reads null). Former Python
// numeric verdicts deleted; this core is
// ONE authority. Python keeps probes only
// (kind plus int/float repr; name text,
// exception types and callables stay
// local). Core unavailable: write faces
// refuse, count reads 0, moment null, fail
// closed. Production callers:
// circuit_breaking, resilience circuit
// breaker, model_gateway router.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CircuitValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "CircuitValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new CircuitValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "circuit value facts carry no verdict");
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
const MAX_THRESHOLD = 1000n;
const MAX_RESET_TIMEOUT = 86400;
const MAX_COUNT = 1000000000000n;
function strictInt(f: Facts, lo: bigint, hi: bigint):
    Record<string, unknown> {
  const value = fact(asObj(f["value"]));
  if (value.kind !== "int" || value.intOverflow ||
      value.int === null || value.int < lo ||
      value.int > hi) {
    return { ok: false, value: null };
  }
  return { ok: true, value: String(value.int) };
}
function threshold(f: Facts): Record<string, unknown> {
  return strictInt(f, 1n, MAX_THRESHOLD);
}
function restoreCount(f: Facts): Record<string, unknown> {
  return strictInt(f, 0n, MAX_COUNT);
}
function count(f: Facts): Record<string, unknown> {
  const value = fact(asObj(f["value"]));
  if (value.kind !== "int" || value.intOverflow ||
      value.int === null || value.int < 0n) {
    // Overflow positive still caps; overflow
    // negative and every garbage shape read 0.
    if (value.kind === "int" && value.intOverflow &&
        typeof asObj(f["value"])["int"] === "string" &&
        asObj(f["value"])["int"] === "overflow_pos") {
      return { ok: true, value: String(MAX_COUNT) };
    }
    return { ok: true, value: "0" };
  }
  return { ok: true,
    value: String(value.int > MAX_COUNT
      ? MAX_COUNT : value.int) };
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
function resetTimeout(f: Facts): Record<string, unknown> {
  const n = finiteFloat(fact(asObj(f["value"])));
  if (n === null || n <= 0 || n > MAX_RESET_TIMEOUT) {
    return { ok: false, value: null };
  }
  return { ok: true, value: String(n) };
}
function epoch(f: Facts): Record<string, unknown> {
  const n = finiteFloat(fact(asObj(f["value"])));
  if (n === null || n < 0) {
    return { ok: false, value: null };
  }
  return { ok: true, value: String(n) };
}
function moment(f: Facts): Record<string, unknown> {
  const n = finiteFloat(fact(asObj(f["value"])));
  if (n === null || n < 0) {
    return { ok: false, value: null };
  }
  return { ok: true, value: String(n) };
}

export interface CircuitValueRequest {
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
const METHODS = new Set(["threshold", "reset_timeout",
  "count", "restore_count", "epoch", "moment"]);
export function dispatchCircuitValue(
  request: CircuitValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.circuit_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown circuit value method: ${String(request.method)}`);
  }
  if (request.method === "threshold") return threshold(params);
  if (request.method === "reset_timeout") {
    return resetTimeout(params);
  }
  if (request.method === "count") return count(params);
  if (request.method === "restore_count") {
    return restoreCount(params);
  }
  if (request.method === "epoch") return epoch(params);
  return moment(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as CircuitValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchCircuitValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
