// Usage value judgement core: deterministic
// numeric boundary verdict behind
// src/common/usage_value.py --
// cache_within_input (cache read+write legs
// clamped to total input), usage_days
// (integral window 0..36500, huge clamps,
// negative/garbage refuse), stored_tokens
// (stored count cleaned 0..1e12, garbage 0),
// stored_estimated (only true True / int 1).
// Former Python numeric verdicts deleted;
// this core is ONE authority. Python keeps
// probes only (kind plus int/float repr,
// string codepoints); label/id-set/text
// shape stays local. Core unavailable:
// cache legs 0,0, days refuse, stored 0,
// estimated false, fail closed. Production
// callers: usage meter and account usage
// ledger. Validator form after Paperclip
// MIT 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class UsageValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "UsageValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new UsageValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "usage value facts carry no verdict");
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
  text: number[] | null;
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
  const rawText = o["text"];
  let text: number[] | null = null;
  if (Array.isArray(rawText)) {
    if (rawText.length > 1024 ||
        rawText.some((c) => typeof c !== "number" ||
          !Number.isInteger(c) || c < 0 || c > 0x10ffff)) {
      return invalid();
    }
    text = rawText as number[];
  } else if (rawText !== null && rawText !== undefined) {
    return invalid();
  }
  return { kind, int, intOverflow, intOverflowPos, float,
    floatOverflow, text };
}
const MAX_DAYS = 36500n;
const MAX_TOKENS = 1000000000000n;
function ok(value: string): Record<string, unknown> {
  return { ok: true, value };
}
function no(): Record<string, unknown> {
  return { ok: false, value: null };
}
function cacheWithinInput(f: Facts): Record<string, unknown> {
  const total = fact(asObj(f["tokens_in"]));
  const readIn = fact(asObj(f["cache_read"]));
  const writeIn = fact(asObj(f["cache_write"]));
  // Production callers pass validated true ints.
  // Former Python min() arithmetic on garbage
  // crashed or rode bool/float shapes; here any
  // non-true-int or overflow leg reads 0,0
  // (fail-closed tightening).
  for (const v of [total, readIn, writeIn]) {
    if (v.kind !== "int" || v.intOverflow || v.int === null) {
      return ok("0,0");
    }
  }
  const t = total.int as bigint;
  const read = (readIn.int as bigint) < t
    ? (readIn.int as bigint) : t;
  const rest = t - read;
  const write = (writeIn.int as bigint) < rest
    ? (writeIn.int as bigint) : rest;
  return ok(`${read},${write}`);
}
// Unicode decimal digit (Nd) block starts, so a
// digit string Python int() accepted keeps its
// verdict; superscript-style isdigit-only text
// Python int() crashed on refuses here.
const ND_STARTS = [
  0x30, 0x660, 0x6f0, 0x7c0, 0x966, 0x9e6, 0xa66,
  0xae6, 0xb66, 0xbe6, 0xc66, 0xce6, 0xd66, 0xde6,
  0xe50, 0xed0, 0xf20, 0x1040, 0x1090, 0x17e0,
  0x1810, 0x1946, 0x19d0, 0x1a80, 0x1a90, 0x1b50,
  0x1bb0, 0x1c40, 0x1c50, 0xa620, 0xa8d0, 0xa900,
  0xa9d0, 0xa9f0, 0xaa50, 0xabf0, 0xff10, 0x104a0,
  0x10d30, 0x11066, 0x110f0, 0x11136, 0x111d0,
  0x112f0, 0x11450, 0x114d0, 0x11650, 0x116c0,
  0x11730, 0x118e0, 0x11950, 0x11c50, 0x11d50,
  0x11da0, 0x11f50, 0x16a60, 0x16ac0, 0x16b50,
  0x1d7ce, 0x1d7d8, 0x1d7e2, 0x1d7ec, 0x1d7f6,
  0x1e140, 0x1e2f0,
];
function digitValue(cp: number): number {
  for (const start of ND_STARTS) {
    if (cp >= start && cp <= start + 9) return cp - start;
  }
  return -1;
}
function usageDays(f: Facts): Record<string, unknown> {
  const value = fact(asObj(f["value"]));
  if (value.kind === "int") {
    if (value.intOverflow) {
      return value.intOverflowPos
        ? ok(String(MAX_DAYS)) : no();
    }
    if (value.int === null || value.int < 0n) return no();
    return ok(String(
      value.int > MAX_DAYS ? MAX_DAYS : value.int));
  }
  if (value.kind === "float") {
    if (value.floatOverflow || value.float === null ||
        !Number.isFinite(value.float) ||
        !Number.isInteger(value.float) ||
        value.float < 0) {
      return no();
    }
    return ok(String(Math.min(value.float, Number(MAX_DAYS))));
  }
  if (value.kind === "str" && value.text !== null) {
    const points = value.text;
    let i = 0;
    let negative = false;
    if (points[0] === 0x2b || points[0] === 0x2d) {
      negative = points[0] === 0x2d;
      i = 1;
    }
    if (i >= points.length) return no();
    let magnitude = 0n;
    for (; i < points.length; i++) {
      const d = digitValue(points[i]);
      if (d < 0) return no();
      if (magnitude <= MAX_DAYS) {
        magnitude = magnitude * 10n + BigInt(d);
      }
    }
    if (negative && magnitude > 0n) return no();
    return ok(String(
      magnitude > MAX_DAYS ? MAX_DAYS : magnitude));
  }
  return no();
}
function storedTokens(f: Facts): Record<string, unknown> {
  const value = fact(asObj(f["value"]));
  if (value.kind === "int") {
    if (value.intOverflow) {
      return ok(value.intOverflowPos
        ? String(MAX_TOKENS) : "0");
    }
    if (value.int === null || value.int < 0n) return ok("0");
    return ok(String(
      value.int > MAX_TOKENS ? MAX_TOKENS : value.int));
  }
  if (value.kind === "float" && !value.floatOverflow &&
      value.float !== null && Number.isFinite(value.float)) {
    if (value.float <= 0) return ok("0");
    if (value.float >= Number(MAX_TOKENS)) {
      return ok(String(MAX_TOKENS));
    }
    return ok(String(Math.trunc(value.float)));
  }
  return ok("0");
}
function storedEstimated(f: Facts): Record<string, unknown> {
  const value = fact(asObj(f["value"]));
  const estimated =
    (value.kind === "bool" && value.int === 1n) ||
    (value.kind === "int" && !value.intOverflow &&
      value.int === 1n);
  return ok(estimated ? "1" : "0");
}

export interface UsageValueRequest {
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
const METHODS = new Set(["cache_within_input", "usage_days",
  "stored_tokens", "stored_estimated"]);
export function dispatchUsageValue(
  request: UsageValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.usage_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown usage value method: ${String(request.method)}`);
  }
  switch (request.method) {
    case "cache_within_input": return cacheWithinInput(params);
    case "usage_days": return usageDays(params);
    case "stored_tokens": return storedTokens(params);
    default: return storedEstimated(params);
  }
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as UsageValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchUsageValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
