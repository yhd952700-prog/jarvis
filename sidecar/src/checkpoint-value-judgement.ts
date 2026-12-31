// Checkpoint value judgement core: deterministic
// numeric boundary verdict behind
// src/common/checkpoint_value.py --
// positive_int (true int 1..high), count
// (true int 0..1e9 else 0), count_clean_zero
// (None or true 0 only), lock_timeout (finite
// 0..604800s), estimate (count * rate / 1e6,
// garbage rate reads 0), payload_numbers
// (version 1, completed count, output bytes
// 0..2^40). Former Python numeric verdicts
// deleted; this core is ONE authority. Python
// keeps probes only (kind plus int/float
// repr); item/scope/status text stays local.
// Core unavailable: positive/lock/payload
// refuse, count/estimate 0, clean-zero false,
// fail closed. Production callers:
// reliability checkpointer and tasks
// checkpoint. Validator form after Paperclip
// MIT 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CheckpointValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "CheckpointValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new CheckpointValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "checkpoint value facts carry no verdict");
}
const KINDS = new Set(["none", "bool", "int", "float",
  "str", "invalid"]);
interface Fact {
  kind: string;
  int: bigint | null;
  intOverflow: boolean;
  intOverflowPos: boolean;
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
  let intOverflowPos = false;
  if (rawInt === "overflow_pos" || rawInt === "overflow_neg") {
    intOverflow = true;
    intOverflowPos = rawInt === "overflow_pos";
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
  return { kind, int, intOverflow, intOverflowPos, float,
    floatOverflow };
}
const MAX_COUNT = 1000000000n;
const MAX_LOCK = 604800;
const MAX_OUTPUT = 1099511627776n;
function ok(value: string): Record<string, unknown> {
  return { ok: true, value };
}
function no(): Record<string, unknown> {
  return { ok: false, value: null };
}
function countOf(value: Fact): bigint {
  if (value.kind !== "int" || value.intOverflow ||
      value.int === null || value.int < 0n ||
      value.int > MAX_COUNT) {
    return 0n;
  }
  return value.int;
}
function positiveInt(f: Facts): Record<string, unknown> {
  const value = fact(asObj(f["value"]));
  const high = fact(asObj(f["high"]));
  if (value.kind !== "int" || value.intOverflow ||
      value.int === null || value.int < 1n) {
    return no();
  }
  // Former Python: 1 <= value <= high for any
  // comparable high; garbage high crashed there,
  // here it refuses (fail closed tightening).
  let within: boolean;
  if (high.kind === "int" && high.intOverflow) {
    within = high.intOverflowPos;
  } else if (high.kind === "int" && high.int !== null) {
    within = value.int <= high.int;
  } else if (high.kind === "float" &&
      high.float !== null && !high.floatOverflow) {
    within = Number(value.int) <= high.float;
  } else {
    return no();
  }
  return within ? ok(String(value.int)) : no();
}
function count(f: Facts): Record<string, unknown> {
  return ok(String(countOf(fact(asObj(f["value"])))));
}
function countCleanZero(f: Facts): Record<string, unknown> {
  const value = fact(asObj(f["value"]));
  const clean = value.kind === "none" ||
    (value.kind === "int" && !value.intOverflow &&
      value.int === 0n);
  return ok(clean ? "1" : "0");
}
function lockTimeout(f: Facts): Record<string, unknown> {
  const value = fact(asObj(f["value"]));
  if ((value.kind !== "int" && value.kind !== "float") ||
      value.floatOverflow || value.float === null ||
      !Number.isFinite(value.float) ||
      value.float < 0 || value.float > MAX_LOCK) {
    return no();
  }
  return ok(String(value.float));
}
function estimate(f: Facts): Record<string, unknown> {
  const events = countOf(fact(asObj(f["events"])));
  const rate = fact(asObj(f["rate"]));
  if ((rate.kind !== "int" && rate.kind !== "float") ||
      rate.floatOverflow || rate.float === null ||
      !Number.isFinite(rate.float) || rate.float < 0) {
    return ok("0");
  }
  return ok(String(Number(events) * rate.float / 1000000));
}
function payloadNumbers(f: Facts): Record<string, unknown> {
  const version = fact(asObj(f["version"]));
  const completed = fact(asObj(f["completed"]));
  const output = fact(asObj(f["output"]));
  // Former Python: version != 1 refused (bool
  // excluded, float 1.0 passed); completed had
  // to equal its cleaned count and not be bool
  // (float 0.0 passed, float 5.0 refused);
  // output true int 0..2^40.
  const versionOk =
    (version.kind === "int" && !version.intOverflow &&
      version.int === 1n) ||
    (version.kind === "float" && version.float === 1);
  const completedOk =
    (completed.kind === "int" && !completed.intOverflow &&
      completed.int !== null && completed.int >= 0n &&
      completed.int <= MAX_COUNT) ||
    (completed.kind === "float" && completed.float === 0);
  const outputOk = output.kind === "int" &&
    !output.intOverflow && output.int !== null &&
    output.int >= 0n && output.int <= MAX_OUTPUT;
  return versionOk && completedOk && outputOk
    ? ok("1") : no();
}

export interface CheckpointValueRequest {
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
const METHODS = new Set(["positive_int", "count",
  "count_clean_zero", "lock_timeout", "estimate",
  "payload_numbers"]);
export function dispatchCheckpointValue(
  request: CheckpointValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.checkpoint_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown checkpoint value method: ${String(request.method)}`);
  }
  switch (request.method) {
    case "positive_int": return positiveInt(params);
    case "count": return count(params);
    case "count_clean_zero": return countCleanZero(params);
    case "lock_timeout": return lockTimeout(params);
    case "estimate": return estimate(params);
    default: return payloadNumbers(params);
  }
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as CheckpointValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchCheckpointValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
