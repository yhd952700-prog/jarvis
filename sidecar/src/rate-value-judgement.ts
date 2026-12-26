// Rate value judgement core: deterministic
// boundary verdict behind
// src/common/rate_value.py -- rate window
// seconds and audio sample rate. A window is
// usable only when finite and within
// [low, high]; a negative/zero window would
// prune every attempt (unlimited rate) and
// NaN would wedge the limiter shut, so junk
// lands on the caller's shipped default.
// Sample rate is a finite integer in
// [1000, 384000] (below 1kHz is not audio,
// above 384kHz malformed for this product),
// else the shipped default. Bool is never a
// rate. Former Python judgement deleted;
// this core is ONE authority. Python keeps
// probes only (kind plus float() repr string;
// bounds/default as repr strings; originals
// never cross). Core unavailable reads fail
// closed to the caller's default.
// Production callers: computer guard rate
// window, voice sample-rate surfaces.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class RateValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "RateValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new RateValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "rate value facts carry no verdict");
}
const KINDS = new Set(["none", "bool", "invalid", "value"]);
function numFact(f: Facts, key: string): number | null {
  const o = asObj(f[key]);
  const kind = o["kind"];
  if (typeof kind !== "string" || !KINDS.has(kind)) {
    return invalid();
  }
  if (kind !== "value") return null;
  const raw = o["value"];
  if (typeof raw !== "string" ||
      !/^-?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$|^-?inf$|^nan$/.test(raw)) {
    return invalid();
  }
  return Number(raw);
}
function boundFact(f: Facts, key: string): number {
  const n = numFact(f, key);
  if (n === null || !Number.isFinite(n)) return invalid();
  return n;
}
function windowRate(f: Facts): string {
  const low = boundFact(f, "low");
  const high = boundFact(f, "high");
  const dflt = boundFact(f, "default");
  const n = numFact(f, "value");
  if (n === null || !Number.isFinite(n) ||
      n < low || n > high) {
    return String(dflt);
  }
  return String(n);
}
const MIN_SAMPLE_RATE = 1000;
const MAX_SAMPLE_RATE = 384000;
function sampleRate(f: Facts): string {
  const dflt = boundFact(f, "default");
  const n = numFact(f, "value");
  if (n === null || !Number.isFinite(n)) {
    return String(Math.trunc(dflt));
  }
  const t = Math.trunc(n);
  if (t < MIN_SAMPLE_RATE || t > MAX_SAMPLE_RATE) {
    return String(Math.trunc(dflt));
  }
  return String(t);
}

export interface RateValueRequest {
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
const METHODS = new Set(["window", "sample_rate"]);
export function dispatchRateValue(
  request: RateValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.rate_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown rate value method: ${String(request.method)}`);
  }
  if (request.method === "window") {
    return { rate: windowRate(params) };
  }
  return { rate: sampleRate(params) };
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as RateValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchRateValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
