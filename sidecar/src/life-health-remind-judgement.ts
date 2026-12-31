// Life health remind judgement core: the
// deterministic verdicts behind
// src/life/health_remind.py -- the space gate,
// the kind whitelist (medication/checkup/habit,
// never diagnosis), the HH:MM time shape with
// dedupe/sort, weekday int dedupe/sort/range,
// the label non-empty gate with its truncation
// limit, the day gate with weekday computation,
// due selection (space/active/weekday/acked
// filtering with time ordering), ack existence
// and dedupe, and list/delete Space selection
// with counts. The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python
// probes staged in the old order, extracting
// typed facts only: equality/truthiness
// booleans, time shape components (length,
// colon, digit mask, hour/minute integers),
// weekday decimal text, label emptiness/length
// and date components. Space, label, schedule
// id and day/time text never cross IPC and are
// refilled locally; JSON storage, the lock and
// uuid stay Python executor work. A core outage
// fails closed: no verdict is fabricated. This
// module never sends anything externally and
// makes no diagnosis; bot_readable and
// sent_externally stay false.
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
// Python coercion/equality/truthiness probes
// stay Python; only their typed facts enter
// IPC. Narrowing registered: gateway-bounded
// plain str/int inputs (life_api) and
// well-formed store rows written by
// add_schedule/ack. Quirks preserved: kind is
// gated before times, times before weekday
// conversion, weekdays before the label gate;
// falsy weekdays mean all seven days; duplicate
// times/weekdays collapse; due rows sort by
// time with stable row order; a duplicate ack
// is a no-op that still returns the row; acked
// matching uses the raw day text locally.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: calls carry the caller's real Space; an
// invalid Space claim travels under the
// global_legacy envelope for the legacy refusal;
// a payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class HealthRemindCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "HealthRemindCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new HealthRemindCoreError(reason, message, params);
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
    return fail(
      "bad_facts", `health remind fact ${key} is not boolean`);
  }
  return value;
}

function intFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail(
      "bad_facts", `health remind fact ${key} is not an integer`);
  }
  return value;
}

function boolArr(value: unknown, key: string): boolean[] {
  return asArr(value).map((item) => {
    if (typeof item !== "boolean") {
      return fail(
        "bad_facts", `health remind fact ${key} is not boolean`);
    }
    return item;
  });
}

function raiseIfError(
  params: Record<string, unknown>,
): Verdict | null {
  const source = params.error_source;
  if (source === null || source === undefined) return null;
  if (typeof source !== "string" || !source) {
    return fail(
      "bad_facts", "health remind error source is not a name");
  }
  return { action: "raise", source };
}

function judgeSpace(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  if (params.space_kind === "blank") {
    return { action: "refuse_space" };
  }
  if (params.space_kind === "ok") return { action: "ok" };
  return fail("bad_facts", "health remind space kind is unknown");
}

function judgeKind(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const eq = boolArr(params.eq, "eq");
  if (eq.length !== 3) {
    return fail("bad_facts", "health remind kind facts incomplete");
  }
  return eq.some(Boolean)
    ? { action: "ok" }
    : { action: "refuse_kind" };
}

// Legacy shape ^([01]\d|2[0-3]):[0-5]\d$ decided
// from typed components: exact length, colon at
// index 2, decimal digits at 0/1/3/4 (Python \d
// is Unicode Nd), ASCII tens digits (the [01]
// and [0-5] classes), hour 0..23, minute 0..59.
function timeValid(item: Record<string, unknown>): boolean {
  const len = intFact(item, "len");
  const colon = boolFact(item, "colon");
  const mask = intFact(item, "mask");
  const hourTensAscii = boolFact(item, "hour_tens_ascii");
  const minuteTensAscii = boolFact(item, "minute_tens_ascii");
  if (len !== 5 || !colon || mask !== 15
      || !hourTensAscii || !minuteTensAscii) return false;
  const hour = item.hour;
  const minute = item.minute;
  if (typeof hour !== "number" || !Number.isInteger(hour)
      || typeof minute !== "number"
      || !Number.isInteger(minute)) {
    return fail(
      "bad_facts", "health remind time components missing");
  }
  return hour >= 0 && hour <= 23 && minute >= 0 && minute <= 59;
}

function judgeTimes(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  if (!boolFact(params, "present")) {
    return { action: "refuse_times" };
  }
  const items = asArr(params.items).map(asObj);
  for (const item of items) {
    if (!timeValid(item)) return { action: "refuse_times" };
  }
  // sorted({str(t)}): valid zero-padded HH:MM
  // sorts by hour then minute; duplicates
  // collapse keeping the first index.
  const seen = new Set<string>();
  const kept: { index: number; hour: number; minute: number }[] = [];
  items.forEach((item, index) => {
    const hour = item.hour as number;
    const minute = item.minute as number;
    const key = `${hour}:${minute}`;
    if (!seen.has(key)) {
      seen.add(key);
      kept.push({ index, hour, minute });
    }
  });
  kept.sort((a, b) => a.hour - b.hour || a.minute - b.minute);
  return { action: "ok", order: kept.map((k) => k.index) };
}

function judgeTimeOne(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  return timeValid(asObj(params.item))
    ? { action: "ok" }
    : { action: "refuse_time" };
}

function judgeWeekdays(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const values = asArr(params.values).map((value) => {
    if (typeof value !== "string" || !/^-?\d+$/.test(value)) {
      return fail(
        "bad_facts", "health remind weekday fact is not decimal");
    }
    return BigInt(value);
  });
  const days = [...new Set(values)].sort(
    (a, b) => (a < b ? -1 : a > b ? 1 : 0));
  if (days.some((d) => d < 0n || d > 6n)) {
    return { action: "refuse_weekdays" };
  }
  return { action: "ok", days: days.map((d) => Number(d)) };
}

function judgeLabel(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  if (boolFact(params, "empty")) return { action: "refuse_label" };
  const length = intFact(params, "length");
  if (length < 0) {
    return fail("bad_facts", "health remind label length negative");
  }
  return { action: "ok", limit: 200, keep: Math.min(length, 200) };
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

function judgeDay(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  if (!boolFact(params, "ok")) return { action: "refuse_day" };
  const year = intFact(params, "year");
  const month = intFact(params, "month");
  const day = intFact(params, "day");
  if (year < 1 || year > 9999 || month < 1 || month > 12
      || day < 1 || day > daysInMonth(year, month)) {
    return fail(
      "bad_facts", "health remind day components out of range");
  }
  // Python date.weekday(): Monday=0. 1970-01-01
  // was a Thursday (=3).
  const delta = daysFromCivil(year, month, day)
    - daysFromCivil(1970, 1, 1);
  const weekday = (((delta + 3) % 7) + 7) % 7;
  return { action: "ok", weekday };
}

function judgeDue(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const weekday = intFact(params, "weekday");
  if (weekday < 0 || weekday > 6) {
    return fail("bad_facts", "health remind weekday out of range");
  }
  const due: {
    row: number; time: number; hour: number; minute: number;
  }[] = [];
  asArr(params.rows).map(asObj).forEach((row, rowIndex) => {
    if (!boolFact(row, "space_eq")) return;
    if (!boolFact(row, "active")) return;
    const days = asArr(row.weekdays).map((value) => {
      if (typeof value !== "number" || !Number.isInteger(value)) {
        return fail(
          "bad_facts", "health remind row weekday not integer");
      }
      return value;
    });
    if (!days.includes(weekday)) return;
    asArr(row.times).map(asObj).forEach((item, timeIndex) => {
      if (boolFact(item, "acked")) return;
      due.push({
        row: rowIndex,
        time: timeIndex,
        hour: intFact(item, "hour"),
        minute: intFact(item, "minute"),
      });
    });
  });
  // Legacy due.sort(key=time): stable, so equal
  // times keep row/time probe order.
  due.sort((a, b) => a.hour - b.hour || a.minute - b.minute);
  return {
    action: "ok",
    due: due.map((d) => ({ row: d.row, time: d.time })),
  };
}

function judgeFind(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const matches = boolArr(params.matches, "matches");
  const index = matches.indexOf(true);
  return index >= 0
    ? { action: "found", index }
    : { action: "refuse_missing" };
}

function judgeAckDedupe(
  params: Record<string, unknown>,
): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  return boolFact(params, "exists")
    ? { action: "skip" }
    : { action: "append" };
}

function judgeSelect(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const matches = boolArr(params.matches, "matches");
  const indices = matches
    .map((match, index) => (match ? index : -1))
    .filter((index) => index >= 0);
  return { action: "ok", indices, count: indices.length };
}

function judgeDelete(params: Record<string, unknown>): Verdict {
  const raised = raiseIfError(params);
  if (raised) return raised;
  const schedules = boolArr(params.schedules, "schedules");
  const acks = boolArr(params.acks, "acks");
  const keep = (flags: boolean[]) => flags
    .map((match, index) => (match ? -1 : index))
    .filter((index) => index >= 0);
  return {
    action: "ok",
    keep_schedules: keep(schedules),
    keep_acks: keep(acks),
    removed: schedules.filter(Boolean).length,
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "health_remind") {
    return fail(
      "unknown_method",
      `unknown health remind method: ${method}`);
  }
  switch (params.phase) {
    case "space": return judgeSpace(params);
    case "kind": return judgeKind(params);
    case "times": return judgeTimes(params);
    case "time_one": return judgeTimeOne(params);
    case "weekdays": return judgeWeekdays(params);
    case "label": return judgeLabel(params);
    case "day": return judgeDay(params);
    case "due": return judgeDue(params);
    case "find": return judgeFind(params);
    case "ack_dedupe": return judgeAckDedupe(params);
    case "select": return judgeSelect(params);
    case "delete": return judgeDelete(params);
    default:
      return fail(
        "unknown_phase",
        `unknown health remind phase: ${String(params.phase)}`);
  }
}

export interface HealthRemindRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail(
      "space_mismatch",
      "payload space does not match envelope space");
  }
}

export function dispatchHealthRemind(
  request: HealthRemindRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.health_remind_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath
    && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as HealthRemindRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchHealthRemind(request),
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
