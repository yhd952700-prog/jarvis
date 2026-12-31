// Delivery value judgement core: deterministic
// boundary verdict behind
// src/common/delivery_value.py -- alert
// channel timeout, severity name, provider
// receipt confirmation, channel dedupe order.
// Timeout is numeric, finite, in (0, 60];
// huge values clamp to 60, junk lands on the
// caller's default (bool is never a timeout).
// Severity reads the canonical name or
// UNKNOWN. A provider receipt counts only
// with a non-empty sid and a non-failed
// status (empty sid / failed status once
// reported sent=True). Dedupe keeps first
// occurrence order over channel hashes.
// Former Python verdicts deleted; this core
// is ONE authority. Python keeps probes only
// (kind plus float() repr string; capped
// label strings; sha256 channel hashes;
// originals -- alert text, channel URLs,
// secrets -- never cross). Title/body text
// shaping and secret-part extraction stay
// local for that reason. Core unavailable
// reads fail closed (default timeout,
// UNKNOWN severity, unconfirmed receipt,
// undeduped channel list).
// Production callers: observability alert
// notify channels, WhatsApp Business send.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DeliveryValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "DeliveryValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new DeliveryValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "delivery value facts carry no verdict");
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
const MAX_TIMEOUT = 60;
function timeout(f: Facts): string {
  const dflt = numFact(f, "default");
  if (dflt === null) return invalid();
  const n = numFact(f, "value");
  if (n === null || !Number.isFinite(n) || n <= 0) {
    return String(dflt);
  }
  return String(Math.min(n, MAX_TIMEOUT));
}
const SEVERITIES = new Set(
  ["LOW", "MEDIUM", "HIGH", "CRITICAL"]);
function severity(f: Facts): string {
  const name = f["name"];
  if (name === null || name === undefined) return "UNKNOWN";
  if (typeof name !== "string" || name.length > 64) {
    return invalid();
  }
  const canon = name.trim().toUpperCase();
  return SEVERITIES.has(canon) ? canon : "UNKNOWN";
}
const FAILED = new Set(
  ["failed", "undelivered", "canceled", "cancelled"]);
function receipt(f: Facts): boolean {
  if (typeof f["is_dict"] !== "boolean" ||
      typeof f["sid_nonempty"] !== "boolean") {
    return invalid();
  }
  if (!f["is_dict"] || !f["sid_nonempty"]) return false;
  const status = f["status"];
  if (status === null || status === undefined) return true;
  if (typeof status !== "string" || status.length > 64) {
    return invalid();
  }
  return !FAILED.has(status.trim().toLowerCase());
}
function dedupe(f: Facts): number[] {
  const hashes = f["hashes"];
  if (!Array.isArray(hashes) || hashes.length > 4096) {
    return invalid();
  }
  const seen = new Set<string>();
  const keep: number[] = [];
  hashes.forEach((h, i) => {
    if (typeof h !== "string" ||
        !/^[0-9a-f]{64}$/.test(h)) {
      invalid();
    }
    if (!seen.has(h as string)) {
      seen.add(h as string);
      keep.push(i);
    }
  });
  return keep;
}

export interface DeliveryValueRequest {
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
  ["timeout", "severity", "receipt", "dedupe"]);
export function dispatchDeliveryValue(
  request: DeliveryValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.delivery_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown delivery value method: ${String(request.method)}`);
  }
  if (request.method === "timeout") {
    return { timeout: timeout(params) };
  }
  if (request.method === "severity") {
    return { severity: severity(params) };
  }
  if (request.method === "receipt") {
    return { ok: receipt(params) };
  }
  return { keep: dedupe(params) };
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as DeliveryValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchDeliveryValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
