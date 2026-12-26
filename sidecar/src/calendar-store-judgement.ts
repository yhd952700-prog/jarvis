// Calendar store judgement core: deterministic
// verdicts behind
// src/calendar_ledger/calendar_store.py --
// validate title/range gates, imported-upsert
// convergence, empty account-set list/delete
// gates and .ics import-row skip rules in
// legacy order. Former Python judgement
// deleted; this core is ONE authority. Python
// keeps probes (sqlite store, icalendar);
// typed facts only cross IPC (booleans,
// counts). Title/uid/account/dates never
// cross IPC. Fail closed. Production caller:
// gateway/calendar_ledger. Validator form
// after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CalendarStoreCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "CalendarStoreCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new CalendarStoreCoreError(reason, message, params);
}
type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "calendar store facts carry no verdict");
}
function probeError(f: Facts): Verdict | null {
  if (f.outcome !== "error") return null;
  const s = f.error_stage;
  return typeof s === "string" && s
    ? { action: "raise", source: s } : invalid();
}
function gate(p: Facts): Verdict {
  switch (p.phase) {
    case "validate": {
      const e = probeError(p);
      if (e) return e;
      if (typeof p.title_empty !== "boolean" ||
          typeof p.end_before_start !== "boolean") {
        return invalid();
      }
      if (p.title_empty) return { action: "refuse_title" };
      if (p.end_before_start) {
        return { action: "refuse_range" };
      }
      return { action: "proceed" };
    }
    case "upsert": {
      const e = probeError(p);
      if (e) return e;
      if (typeof p.uid_empty !== "boolean" ||
          typeof p.match_count !== "number" ||
          !Number.isInteger(p.match_count) ||
          p.match_count < 0) return invalid();
      if (p.uid_empty) return { action: "insert_new" };
      if (p.match_count === 0) return { action: "insert" };
      return { action: "update_keep",
        extra_count: p.match_count - 1 };
    }
    case "account_set": {
      const e = probeError(p);
      if (e) return e;
      if (typeof p.filtered !== "boolean" ||
          typeof p.account_count !== "number" ||
          !Number.isInteger(p.account_count) ||
          p.account_count < 0) return invalid();
      return p.filtered && p.account_count === 0
        ? { action: "empty" } : { action: "proceed" };
    }
    case "import_row": {
      const e = probeError(p);
      if (e) return e;
      if (typeof p.summary_empty !== "boolean" ||
          typeof p.has_dtstart !== "boolean" ||
          typeof p.inverted !== "boolean") {
        return invalid();
      }
      if (p.summary_empty || !p.has_dtstart) {
        return { action: "skip" };
      }
      if (p.inverted) return { action: "skip" };
      return { action: "proceed" };
    }
    default:
      return fail("unknown_phase",
        `unknown calendar store phase: ${String(p.phase)}`);
  }
}
export interface CalendarStoreRequest {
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
const METHODS = new Set(["add", "upsert", "list",
  "delete", "import"]);
export function dispatchCalendarStore(
  request: CalendarStoreRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.calendar_store_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown calendar store method: ${String(request.method)}`);
  }
  return gate(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as CalendarStoreRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchCalendarStore(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
