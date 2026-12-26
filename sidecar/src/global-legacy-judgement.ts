// Global legacy claim-window judgement core:
// deterministic verdicts behind
// src/common/global_legacy.py -- Hughes
// 2026-12-18 ruling: unclaimed global_legacy
// rows stay visible by default for 30 days
// after legacy_registered_at, then default
// invisible (never auto-deleted, claimable
// back). Former Python judgement deleted;
// this core is ONE authority for the window,
// deadline, visibility and SQL cutoff.
// Python keeps probes (ISO parsing, claimed
// boolean, SQL clause text); typed facts
// only cross IPC (booleans, epoch us).
// space_id / date text never cross IPC.
// Fail closed. Production callers:
// ai/knowledge/memory, gateway
// account_memory/account_usage,
// kernels/memory. Validator form after
// Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class GlobalLegacyCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "GlobalLegacyCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new GlobalLegacyCoreError(reason, message, params);
}
type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "global legacy facts carry no verdict");
}
function bool(f: Facts, k: string): boolean {
  if (typeof f[k] !== "boolean") return invalid();
  return f[k] as boolean;
}
function epochUs(f: Facts, k: string): number {
  const v = f[k];
  if (typeof v !== "number" || !Number.isSafeInteger(v)) {
    return invalid();
  }
  return v;
}
function epochUsOrNull(f: Facts, k: string): number | null {
  if (f[k] === null) return null;
  return epochUs(f, k);
}
const WINDOW_DAYS = 30;
const WINDOW_US = WINDOW_DAYS * 24 * 60 * 60 * 1000 * 1000;
function gate(method: string, p: Facts): Verdict {
  switch (method) {
    case "window":
      return { window_days: WINDOW_DAYS };
    case "deadline": {
      const registered = epochUsOrNull(p, "registered_us");
      return {
        deadline_us: registered === null
          ? null : registered + WINDOW_US,
        window_days: WINDOW_DAYS,
      };
    }
    case "visible": {
      const claimed = bool(p, "claimed");
      const registered = epochUsOrNull(p, "registered_us");
      const now = epochUs(p, "now_us");
      if (claimed) return { visible: true };
      if (registered === null) return { visible: true };
      return { visible: now <= registered + WINDOW_US };
    }
    case "cutoff": {
      const now = epochUs(p, "now_us");
      return {
        cutoff_us: now - WINDOW_US,
        window_days: WINDOW_DAYS,
      };
    }
    default:
      return fail("unknown_method",
        `unknown global legacy method: ${method}`);
  }
}
export interface GlobalLegacyRequest {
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
  ["window", "deadline", "visible", "cutoff"]);
export function dispatchGlobalLegacy(
  request: GlobalLegacyRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.global_legacy_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown global legacy method: ${String(request.method)}`);
  }
  return gate(request.method, params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as GlobalLegacyRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchGlobalLegacy(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
