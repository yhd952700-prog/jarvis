// Speech value judgement core: deterministic
// boundary verdict behind
// src/common/speech_value.py -- transcript
// segment bounds (finite, 0 <= start <= end),
// recording chunk seconds ([0.01, 10] else
// the 0.1 default), voice setting ms to
// seconds (junk reads the default, finite
// clamps to the validated range), and
// diarization speaker count (-1 auto or
// strict int 1..64). Bool/NaN/Inf/junk
// never pass. Former Python verdicts
// deleted; this core is ONE authority.
// Python keeps probes only (kind plus
// float()/int repr; no transcript text,
// audio or settings payload crosses).
// Core unavailable reads fail safe:
// bounds/speakers None, chunk/setting
// shipped defaults. Production callers:
// simultaneous segment bounds, diarization
// speaker count, voice session chunk and
// barge-in/end-of-speech settings.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SpeechValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "SpeechValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new SpeechValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "speech value facts carry no verdict");
}
const KINDS = new Set(["none", "bool_true", "bool_false",
  "str", "invalid", "value", "int"]);
function numFact(o: Facts): { kind: string; n: number | null } {
  const kind = o["kind"];
  if (typeof kind !== "string" || !KINDS.has(kind)) {
    return invalid();
  }
  if (kind !== "value" && kind !== "int") {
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
  if ((kind !== "value" && kind !== "int") || n === null ||
      !Number.isFinite(n)) {
    return null;
  }
  return n;
}
function segment(f: Facts): Record<string, unknown> {
  const start = finiteOf(asObj(f["start"]));
  const end = finiteOf(asObj(f["end"]));
  if (start === null || end === null ||
      start < 0 || end < start) {
    return { value: null };
  }
  return { value: [String(start), String(end)] };
}
function chunk(f: Facts): Record<string, unknown> {
  const n = finiteOf(asObj(f["value"]));
  if (n === null || n < 0.01 || n > 10) {
    return { value: "0.1" };
  }
  return { value: String(n) };
}
function setting(f: Facts): Record<string, unknown> {
  const dflt = finiteOf(asObj(f["default_ms"]));
  const low = finiteOf(asObj(f["low_ms"]));
  const high = finiteOf(asObj(f["high_ms"]));
  if (dflt === null || low === null || high === null) {
    return invalid();
  }
  let n = finiteOf(asObj(f["value_ms"]));
  if (n === null) n = dflt;
  const clamped = Math.min(Math.max(n, low), high);
  return { value: String(clamped / 1000) };
}
function speakers(f: Facts): Record<string, unknown> {
  const { kind, n } = numFact(asObj(f["value"]));
  if (kind !== "int" || n === null ||
      !(n === -1 || (n >= 1 && n <= 64))) {
    return { value: null };
  }
  return { value: String(n) };
}

export interface SpeechValueRequest {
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
const METHODS = new Set(["segment", "chunk", "setting",
  "speakers"]);
export function dispatchSpeechValue(
  request: SpeechValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.speech_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown speech value method: ${String(request.method)}`);
  }
  if (request.method === "segment") return segment(params);
  if (request.method === "chunk") return chunk(params);
  if (request.method === "setting") return setting(params);
  return speakers(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as SpeechValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchSpeechValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
