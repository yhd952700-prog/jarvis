// Duration value judgement core: deterministic
// boundary verdict behind
// src/common/duration_value.py -- a usable
// duration is finite and within [low, high]
// (default ceiling 10 years in seconds), bool/
// None/malformed never a duration. The clamp
// matters: NaN comparisons are all False, so
// max(low, min(high, nan)) silently picks an
// endpoint (longest TTL, shortest retention,
// busiest poll); here non-finite falls back to
// the safe default, only finite out-of-range
// clamps. Former Python judgement deleted;
// this core is ONE authority. Python keeps
// probes only (value kind plus float() repr
// strings for value, bounds and default, so
// exact IEEE doubles cross IPC as text;
// originals never cross). Core unavailable
// reads fail closed (None, or the caller's
// safe default), never fabricated.
// Production callers: ai/context_compression,
// ai/host_command/approval, ai/providers,
// ai/resident_pump, automation/confirm,
// avatar_state/engine, avatar_state/persistence,
// gateway/inbox_store, gateway/rate_limiter,
// integrations/paperclip/task_dispatch,
// model_hub/oauth, observability/alerts/models,
// permission_center/claim_sweeper,
// permission_center/service,
// permission_center/store,
// reliability/checkpointer, security/jwt_handler,
// tasks/local_scheduler.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DurationValueCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "DurationValueCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new DurationValueCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "duration value facts carry no verdict");
}
const KINDS = new Set(["none", "bool", "invalid", "value"]);
// Probed float fact: {kind, value}; finite number
// or null when kind is not a usable value.
function probed(f: Facts, key: string): number | null {
  const o = asObj(f[key]);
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
function bound(f: Facts, key: string): number {
  const n = probed(f, key);
  if (n === null) return invalid();
  return n;
}
function show(n: number): string {
  return Object.is(n, -0) ? "-0.0" : String(n);
}
function verdict(method: string, f: Facts): string | null {
  const n = probed(f, "value");
  const low = bound(f, "low");
  const high = bound(f, "high");
  if (method === "clamped") {
    if (n === null) {
      const d = probed(f, "default");
      return d === null ? invalid() : show(d);
    }
    return show(Math.max(low, Math.min(high, n)));
  }
  if (n !== null && n >= low && n <= high) return show(n);
  if (method === "bounded") return null;
  const d = probed(f, "default");
  return d === null ? invalid() : show(d);
}

export interface DurationValueRequest {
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
const METHODS = new Set(["bounded", "or_default", "clamped"]);
export function dispatchDurationValue(
  request: DurationValueRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.duration_value_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown duration value method: ${String(request.method)}`);
  }
  return { duration: verdict(request.method, params) };
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as DurationValueRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchDurationValue(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
