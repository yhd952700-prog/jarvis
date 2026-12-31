// Volume value judgement core: deterministic
// boundary verdict behind
// src/common/volume_value.py -- amplitude
// clamps to [-1, 1], a volume setting is
// finite and in [low, high] (explicit 0 mute
// kept), RMS loudness of a chunk with any
// non-finite/bool/junk sample reads as
// silence 0.0. The traps: NaN RMS whose
// rms < MIN_RMS check is False so a corrupt
// recording bypassed too-quiet gates, Inf or
// huge samples squaring to Inf and reading
// as maximum loudness. Finite RMS scales by
// max-abs before squaring, so huge/tiny
// amplitudes neither overflow nor underflow.
// Former Python judgement deleted; this core
// is ONE authority. Python keeps probes only
// (value kind plus float() repr string per
// sample; default/low/high as float repr
// facts; originals never cross). Core
// unavailable reads fail closed (safe
// default / silence), never fabricated.
// Production callers: voice/vad,
// voice/voiceprint, voice/wake (rms_volume).
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class VolumeValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "VolumeValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new VolumeValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "volume value facts carry no verdict");
}
const KINDS = new Set(["none", "bool", "invalid", "value"]);
// Probed float fact: {kind, value}; finite number
// or null when kind is not a usable value.
function probedFact(o: Facts): number | null {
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
function probed(f: Facts, key: string): number | null {
  return probedFact(asObj(f[key]));
}
// Typed float fact (default/low/high):
// {kind: "float", value: "<repr>"}; an invalid
// default fact refuses so Python re-raises its
// own float(default) error, as before.
function floatFact(f: Facts, key: string): number {
  const o = asObj(f[key]);
  const raw = o["value"];
  if (o["kind"] !== "float" || typeof raw !== "string" ||
      raw.trim() === "") {
    return invalid();
  }
  return Number(raw);
}
function out(n: number): string {
  return Object.is(n, -0) ? "-0" : String(n);
}
function clamped(f: Facts): string {
  const n = probed(f, "value");
  if (n === null) return out(floatFact(f, "default"));
  return out(Math.max(-1, Math.min(1, n)));
}
function orDefault(f: Facts): string {
  const n = probed(f, "value");
  const low = floatFact(f, "low");
  const high = floatFact(f, "high");
  if (n === null || n < low || n > high) {
    return out(floatFact(f, "default"));
  }
  return out(n);
}
function rms(f: Facts): string {
  const raw = f["samples"];
  if (!Array.isArray(raw)) return invalid();
  const values: number[] = [];
  for (const sample of raw) {
    const n = probedFact(asObj(sample));
    if (n === null) return "0";
    values.push(n);
  }
  if (!values.length) return "0";
  let scale = 0;
  for (const v of values) scale = Math.max(scale, Math.abs(v));
  if (scale === 0) return "0";
  let sum = 0;
  for (const v of values) {
    const s = v / scale;
    sum += s * s;
  }
  return out(scale * Math.sqrt(sum / values.length));
}

export interface VolumeValueRequest {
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
  ["clamped_amplitude", "volume_or_default", "rms"]);
export function dispatchVolumeValue(
  request: VolumeValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.volume_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown volume value method: ${String(request.method)}`);
  }
  const volume = request.method === "clamped_amplitude"
    ? clamped(params)
    : request.method === "volume_or_default"
      ? orDefault(params) : rms(params);
  return { volume };
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as VolumeValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchVolumeValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
