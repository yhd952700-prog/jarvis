// Voice value judgement core: deterministic
// boundary verdict behind
// src/common/voice_value.py -- session
// latency budget ms (digit-string env
// contract or strict positive int within
// 600000, else shipped default),
// transcribe budget (env override else
// 2000 + 250 per audio second, capped),
// cloud TTS spend (finite non-negative,
// round-half-even 6dp, junk/negative
// reads zero never widening the cap),
// TTS char count (finite non-negative
// truncated, capped), and turn timing
// diagnostic (finite 0..3600000 else
// absent). Bool/NaN/Inf/junk never pass.
// Former Python verdicts deleted; this
// core is ONE authority. Python keeps
// probes only (kind plus float repr; no
// ledger/env text crosses IPC). Core
// unavailable reads fail safe: budget
// default, transcribe base 2000, spend
// and chars zero, timing absent.
// Production callers: voice session
// budgets, TTS providers spend/chars,
// voice turns timing.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class VoiceValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "VoiceValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new VoiceValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "voice value facts carry no verdict");
}
const KINDS = new Set(["none", "bool_true", "bool_false",
  "digit_str", "str_num", "str", "absent", "invalid", "value"]);
function numFact(o: Facts): { kind: string; n: number | null } {
  const kind = o["kind"];
  if (typeof kind !== "string" || !KINDS.has(kind)) {
    return invalid();
  }
  if (kind !== "value" && kind !== "digit_str" &&
      kind !== "str_num") {
    return { kind, n: null };
  }
  const raw = o["value"];
  if (typeof raw !== "string" ||
      !/^-?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$|^-?inf$|^nan$/
        .test(raw)) {
    return invalid();
  }
  return { kind, n: Number(raw) };
}
function finiteOf(o: Facts): number | null {
  const { kind, n } = numFact(o);
  if ((kind !== "value" && kind !== "digit_str" &&
       kind !== "str_num") || n === null ||
      !Number.isFinite(n)) {
    return null;
  }
  return n;
}
const MAX_BUDGET_MS = 600000;
function budgetVerdict(o: Facts): number | null {
  const { kind, n } = numFact(o);
  if ((kind !== "value" && kind !== "digit_str") ||
      n === null || !Number.isFinite(n) ||
      n !== Math.trunc(n) || n < 1 || n > MAX_BUDGET_MS) {
    return null;
  }
  return n;
}
function budget(f: Facts): Record<string, unknown> {
  const dflt = finiteOf(asObj(f["default"]));
  if (dflt === null) return invalid();
  const n = budgetVerdict(asObj(f["value"]));
  return { value: String(n === null ? dflt : n) };
}
function transcribe(f: Facts): Record<string, unknown> {
  const env = budgetVerdict(asObj(f["env"]));
  if (env !== null) return { value: String(env) };
  let seconds = finiteOf(asObj(f["audio"]));
  if (seconds === null || seconds < 0) seconds = 0;
  return { value: String(Math.min(MAX_BUDGET_MS,
    Math.trunc(2000 + 250 * seconds))) };
}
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
function spend(f: Facts): Record<string, unknown> {
  const n = finiteOf(asObj(f["value"]));
  if (n === null || n < 0) return { value: "0" };
  return { value: String(round6(n)) };
}
function chars(f: Facts): Record<string, unknown> {
  const n = finiteOf(asObj(f["value"]));
  if (n === null || n < 0) return { value: "0" };
  return { value: String(Math.min(10000000, Math.trunc(n))) };
}
function timing(f: Facts): Record<string, unknown> {
  const n = finiteOf(asObj(f["value"]));
  if (n === null || n < 0 || n > 3600000) {
    return { value: null };
  }
  return { value: String(n) };
}

export interface VoiceValueRequest {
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
const METHODS = new Set(["budget", "transcribe", "spend",
  "chars", "timing"]);
export function dispatchVoiceValue(
  request: VoiceValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.voice_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown voice value method: ${String(request.method)}`);
  }
  if (request.method === "budget") return budget(params);
  if (request.method === "transcribe") return transcribe(params);
  if (request.method === "spend") return spend(params);
  if (request.method === "chars") return chars(params);
  return timing(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as VoiceValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchVoiceValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
