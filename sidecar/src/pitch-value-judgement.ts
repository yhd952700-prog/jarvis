// Pitch value judgement core: deterministic
// boundary verdict behind
// src/common/pitch_value.py -- a MIDI pitch
// is a strict int in [0, 127], a transpose
// shift a strict int in [-127, 127]
// semitones, and a transposed pitch refuses
// (never clamps/wraps) when either side is
// invalid or the result leaves [0, 127].
// The traps: a malformed pitch byte >=128
// that transpose-by-negative silently
// rewrote into valid-looking bytes, and
// JSON true accepted as a +1 shift. Bool,
// floats (even integral), numeric strings
// and junk refuse as null. Former Python
// judgement deleted; this core is ONE
// authority. Python keeps probes only
// (value kind plus strict-int string;
// originals never cross). Core unavailable
// reads fail closed (null), never guessed.
// Production caller: gateway biz_api
// semitones validation.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class PitchValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "PitchValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new PitchValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "pitch value facts carry no verdict");
}
const KINDS = new Set(["none", "bool", "invalid", "value"]);
// Probed strict-int fact: {kind, value}; BigInt
// or null when kind is not a usable value.
// A malformed value string refuses: probes
// only ever send str(int), so anything else
// is a broken contract, not a pitch.
function probed(f: Facts, key: string): bigint | null {
  const o = asObj(f[key]);
  const kind = o["kind"];
  if (typeof kind !== "string" || !KINDS.has(kind)) {
    return invalid();
  }
  if (kind !== "value") return null;
  const raw = o["value"];
  if (typeof raw !== "string" ||
      !/^-?\d+$/.test(raw)) {
    return invalid();
  }
  return BigInt(raw);
}
function inRange(n: bigint | null,
  low: bigint, high: bigint): string | null {
  if (n === null || n < low || n > high) return null;
  return n.toString();
}
function midiPitch(f: Facts): string | null {
  return inRange(probed(f, "value"), 0n, 127n);
}
function semitones(f: Facts): string | null {
  return inRange(probed(f, "value"), -127n, 127n);
}
function transposed(f: Facts): string | null {
  const base = probed(f, "pitch");
  const shift = probed(f, "semitones");
  if (base === null || base < 0n || base > 127n) {
    return null;
  }
  if (shift === null || shift < -127n || shift > 127n) {
    return null;
  }
  return inRange(base + shift, 0n, 127n);
}

export interface PitchValueRequest {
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
const METHODS = new Set(
  ["midi_pitch", "semitones", "transposed_pitch"]);
export function dispatchPitchValue(
  request: PitchValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.pitch_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown pitch value method: ${String(request.method)}`);
  }
  const pitch = request.method === "midi_pitch"
    ? midiPitch(params)
    : request.method === "semitones"
      ? semitones(params) : transposed(params);
  return { pitch };
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as PitchValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchPitchValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
