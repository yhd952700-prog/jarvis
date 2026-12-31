// Life care judgement core: the deterministic
// verdicts behind src/life/care.py -- the space
// gate, optional-date gates, stale/interval
// threshold gate, name/relation text gates with
// truncation limits, annual recurrence (Feb 29
// lands Feb 28 in non-leap years) with the lead
// window, stale-contact threshold with reminder
// cooldown, update existence gate and list
// selection. The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python
// probes staged in the old order, extracting
// typed facts only: equality/truthiness/
// comparison booleans, date components, day
// offsets and threshold integers. Names,
// relations, date text, space and person ids
// never cross IPC and are refilled locally;
// JSON storage stays Python executor work. A
// core outage fails closed: no verdict is
// fabricated. This module never sends anything
// externally; sent_externally stays false.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*; packages/shared
// package.json license=MIT, root LICENSE MIT; no
// enterprise/ee/AGPL/BSL/SSPL paths), upstream not
// checked out or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python coercion/equality/truthiness/comparison
// probes stay Python; only their typed facts
// enter IPC. Quirks preserved: optional dates
// are gated only when truthy and re-probed for
// the stored row; int(stale_days) is probed
// before int(min_interval_days) and the second
// conversion is skipped when the first already
// refuses; annual recurrence tries this year
// then next and breaks on the first lead-window
// hit; int(lead_days) is probed only when the
// annual day is not already past; the cooldown
// is computed before the stale threshold probe.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: care calls carry the caller's real Space;
// an invalid Space claim travels under the
// global_legacy envelope for the legacy refusal;
// a payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class LifeCareCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "LifeCareCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new LifeCareCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail("bad_facts", `life care fact ${key} is not boolean`);
  }
  return value;
}

function nullableBoolFact(
  fact: Record<string, unknown>, key: string,
): boolean | null {
  const value = fact[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail("bad_facts", `life care fact ${key} is not boolean`);
  }
  return value;
}

function intFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail("bad_facts", `life care fact ${key} is not an integer`);
  }
  return value;
}

function raiseIfError(params: Record<string, unknown>): Verdict | null {
  const source = params.error_source;
  if (source === null || source === undefined) return null;
  if (typeof source !== "string" || !source) {
    return fail("bad_facts", "life care error source is not a name");
  }
  return { action: "raise", source };
}

function judgeSpace(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  if (params.space_kind === "blank") return { action: "refuse_space" };
  if (params.space_kind === "ok") return { action: "ok" };
  return fail("bad_facts", "life care space kind is unknown");
}

function isLeap(year: number): boolean {
  return year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
}

function daysInMonth(year: number, month: number): number {
  const table = [31, isLeap(year) ? 29 : 28, 31, 30, 31, 30,
    31, 31, 30, 31, 30, 31];
  return table[month - 1];
}

// Howard Hinnant days-from-civil; exact for the
// full Python date range (years 1..9999).
function daysFromCivil(y: number, m: number, d: number): number {
  const yy = m <= 2 ? y - 1 : y;
  const era = Math.floor(yy / 400);
  const yoe = yy - era * 400;
  const mp = m > 2 ? m - 3 : m + 9;
  const doy = Math.floor((153 * mp + 2) / 5) + d - 1;
  const doe = yoe * 365 + Math.floor(yoe / 4)
    - Math.floor(yoe / 100) + doy;
  return era * 146097 + doe;
}

function isoOf(y: number, m: number, d: number): string {
  const pad = (v: number, w: number) => String(v).padStart(w, "0");
  return `${pad(y, 4)}-${pad(m, 2)}-${pad(d, 2)}`;
}

function judgeDay(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  if (!boolFact(params, "ok")) return { action: "refuse_day" };
  const year = intFact(params, "year");
  const month = intFact(params, "month");
  const day = intFact(params, "day");
  if (year < 1 || year > 9999 || month < 1 || month > 12
      || day < 1 || day > daysInMonth(year, month)) {
    return fail("bad_facts", "life care day components out of range");
  }
  return { action: "ok", year, month, day, iso: isoOf(year, month, day) };
}

function judgeThresholds(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  if (boolFact(params, "stale_lt_1")) {
    return { action: "refuse_thresholds" };
  }
  const minLt0 = nullableBoolFact(params, "min_lt_0");
  if (minLt0 === null) {
    return fail("bad_facts", "life care threshold fact missing");
  }
  return minLt0 ? { action: "refuse_thresholds" } : { action: "ok" };
}

function judgeText(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const empty = boolFact(params, "empty");
  if (params.field === "name") {
    return empty
      ? { action: "refuse_text_empty", limit: 100 }
      : { action: "ok", limit: 100 };
  }
  if (params.field === "relation") {
    return { action: "ok", limit: 50 };
  }
  return fail("bad_facts", "life care text field is unknown");
}

function judgePick(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  return { action: boolFact(params, "truthy") ? "keep" : "blank" };
}

function judgePresent(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  return { action: boolFact(params, "truthy") ? "present" : "absent" };
}

function judgePersonSpace(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  return { action: boolFact(params, "unequal") ? "skip" : "include" };
}

function judgeAnnual(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const originMonth = intFact(params, "origin_month");
  const originDay = intFact(params, "origin_day");
  const nowYear = intFact(params, "now_year");
  const nowMonth = intFact(params, "now_month");
  const nowDay = intFact(params, "now_day");
  const offset = intFact(params, "year_offset");
  if (offset !== 0 && offset !== 1) {
    return fail("bad_facts", "life care year offset is unknown");
  }
  const year = nowYear + offset;
  if (year > 9999) return { action: "raise_year_range", year };
  // Legacy _annual_on: date(year, month, day), and
  // only a Feb 29 origin in a non-leap year falls
  // back to Feb 28.
  let day = originDay;
  if (originMonth === 2 && originDay === 29 && !isLeap(year)) day = 28;
  const daysLeft = daysFromCivil(year, originMonth, day)
    - daysFromCivil(nowYear, nowMonth, nowDay);
  return {
    action: "ok", year, month: originMonth, day,
    iso: isoOf(year, originMonth, day), days_left: daysLeft,
  };
}

function judgeLead(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const daysLeft = intFact(params, "days_left");
  if (daysLeft < 0) return { action: "skip" };
  const lead = params.lead;
  if (typeof lead !== "string" || !/^-?\d+$/.test(lead)) {
    return fail("bad_facts", "life care lead fact missing");
  }
  return {
    action: BigInt(daysLeft) <= BigInt(lead) ? "include" : "skip",
  };
}

function judgeDelta(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const days = daysFromCivil(
    intFact(params, "now_year"), intFact(params, "now_month"),
    intFact(params, "now_day"))
    - daysFromCivil(
      intFact(params, "other_year"), intFact(params, "other_month"),
      intFact(params, "other_day"));
  return { action: "ok", days };
}

function judgeCooled(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  if (!boolFact(params, "reminded_truthy")) {
    return { action: "ok", cooled: true };
  }
  const ge = nullableBoolFact(params, "delta_ge_min");
  if (ge === null) {
    return fail("bad_facts", "life care cooldown fact missing");
  }
  return { action: "ok", cooled: ge };
}

function judgeStale(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const ge = boolFact(params, "idle_ge_stale");
  const cooled = boolFact(params, "cooled");
  return { action: ge && cooled ? "include" : "skip" };
}

function judgeFind(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const matches = asArr(params.matches);
  for (let i = 0; i < matches.length; i += 1) {
    if (typeof matches[i] !== "boolean") {
      return fail("bad_facts", "life care match fact is not boolean");
    }
    if (matches[i]) return { action: "found", index: i };
  }
  return { action: "refuse_missing" };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "life_care") {
    return fail(
      "unknown_method", `unknown life care method: ${method}`);
  }
  switch (params.phase) {
    case "space": return judgeSpace(params);
    case "day": return judgeDay(params);
    case "thresholds": return judgeThresholds(params);
    case "text": return judgeText(params);
    case "pick": return judgePick(params);
    case "present": return judgePresent(params);
    case "person_space": return judgePersonSpace(params);
    case "annual": return judgeAnnual(params);
    case "lead": return judgeLead(params);
    case "delta": return judgeDelta(params);
    case "cooled": return judgeCooled(params);
    case "stale": return judgeStale(params);
    case "find": return judgeFind(params);
    case "sort_gate": {
      const raised = raiseIfError(params);
      return raised ?? { action: "ok" };
    }
    default:
      return fail(
        "unknown_phase",
        `unknown life care phase: ${String(params.phase)}`);
  }
}

export interface LifeCareRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchLifeCare(
  request: LifeCareRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.life_care_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as LifeCareRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchLifeCare(request),
      }),
    );
  } catch (error) {
    const err = error as Error & {
      reason?: string;
      params?: Record<string, unknown>;
    };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: {
          name: err.name,
          message: err.message,
          reason: err.reason,
          params: err.params,
        },
      }),
    );
    process.exitCode = 1;
  }
}
