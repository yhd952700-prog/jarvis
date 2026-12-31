// Daily run judgement core: the deterministic verdicts
// behind the six daily local-scheduler jobs
// (backup / retention / memory_sleep in
// src/tasks/local_handlers.py and morning_brief /
// content_patrol / daily_summary via
// src/tasks/reminder_time.py) -- the next local
// hour:minute run (naive now read as UTC, converted
// to the local timezone, today's target already
// reached -- exactly at target included -- rolls to
// tomorrow), the hour/minute validation order and
// overflow kinds, the per-day job_key date suffix,
// and the seed now-source choice (explicit now vs
// scheduler clock). The two former Python copies of
// the next-run judgement (_next_daily_run and
// next_local_hour_run) are deleted; this core is the
// ONE authority. It stores nothing and reads
// nothing -- Python keeps the local_timezone /
// datetime / tzinfo / date probes, the scheduler,
// enqueue and the job bodies (data plane), passing
// typed facts only (local wall-clock fields, fold,
// __index__ numeric facts, probe error presence);
// job_key prefixes never cross, they are refilled
// locally. A probe exception is re-raised locally
// from the source this core selects in the old
// evaluation order. Cold path (daily seed / handler
// self-reschedule); a core outage fails closed and
// no run_at, job_key or seed verdict is fabricated,
// so daily chains stall loudly instead of forking
// on a guessed day.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/
// SSPL code in these paths. See sidecar/NOTICE.md
// and compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement):
// the rules are JARVIS's own judgement, moved here
// verbatim. Quirks preserved: a falsy now means
// wall clock; naive now is UTC, never local; the
// rollover comparison is target <= current at
// microsecond resolution, so exactly-at-target
// rolls to tomorrow; a same-day target keeps the
// current fold (datetime.replace semantics) across
// the ambiguous hour, while the +1 day rollover
// resets fold to 0 (timedelta semantics); hour is validated before minute
// (index probe, C-long overflow, C-int overflow,
// range), matching CPython datetime.replace;
// rolling past 9999-12-31 is the platform
// OverflowError; the job_key suffix is the target
// date ISO form with a 4-digit zero-padded year.
// Narrowing registered: non-datetime now operands
// and datetime subclasses overriding field
// attributes keep their Python probes locally and
// this core selects the error source / verdict for
// the extracted facts; a non-int minute operand's
// __index__ probe is deferred until the hour
// conversion has been judged (two-phase), exactly
// as datetime.replace converts hour, then minute,
// then range-validates hour, then minute.
// Job key prefixes stay Python-side identifiers
// (data plane); date selection lives here.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (the local scheduler is
// owner-global; no Space data crosses); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DailyRunCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DailyRunCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DailyRunCoreError(reason, message, params);
}

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function hasError(params: Record<string, unknown>, key: string): boolean {
  const errors = asObj(params.errors);
  return typeof errors[key] === "string" && errors[key] !== "";
}

function raiseSource(source: string): Record<string, unknown> {
  return { action: "raise", source };
}

const C_LONG_MAX = 9223372036854775807n;
const C_LONG_MIN = -9223372036854775808n;
const C_INT_MAX = 2147483647n;
const C_INT_MIN = -2147483648n;

type Verdict = Record<string, unknown>;

// Convert one __index__ fact the way CPython
// datetime.replace does: C-long conversion first,
// then C-int. Range validation is a separate later
// pass (hour range before minute range, both after
// both conversions), so an out-of-range hour still
// probes a non-int minute operand, while an hour
// conversion failure never does. Returns the
// numeric value or an error verdict.
function convertField(fact: unknown): number | Verdict {
  const obj = asObj(fact);
  if (typeof obj.value !== "string" || !/^-?\d+$/.test(obj.value)) {
    return fail("bad_fact", "field fact must carry an integer string");
  }
  const value = BigInt(obj.value);
  if (value > C_LONG_MAX || value < C_LONG_MIN) {
    return {
      action: "raise_overflow",
      message_kind: "int_too_large_c_long",
    };
  }
  if (value > C_INT_MAX) {
    return { action: "raise_overflow", message_kind: "greater_maximum" };
  }
  if (value < C_INT_MIN) {
    return { action: "raise_overflow", message_kind: "less_minimum" };
  }
  return Number(value);
}

function rangeVerdict(
  num: number,
  max: number,
  rangeKind: string,
): Verdict | null {
  return num < 0 || num > max
    ? { action: "raise_value", message_kind: rangeKind }
    : null;
}

function isLeap(year: number): boolean {
  return year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
}

function daysInMonth(year: number, month: number): number {
  return [
    31, isLeap(year) ? 29 : 28, 31, 30, 31, 30,
    31, 31, 30, 31, 30, 31,
  ][month - 1];
}

function intField(obj: Record<string, unknown>, key: string): number {
  const value = obj[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail("bad_fact", `fact field ${key} must be an integer`);
  }
  return value;
}

function nextRunOp(params: Record<string, unknown>): Verdict {
  // Old evaluation order: local_timezone(), now
  // truthiness, tzinfo, naive replace, astimezone,
  // then replace(hour=, minute=) validation.
  for (const source of [
    "tz", "now_bool", "tzinfo", "replace_tz", "astimezone", "fields",
  ]) {
    if (hasError(params, source)) return raiseSource(source);
  }
  if (hasError(params, "hour_index")) return raiseSource("hour_index");
  const hour = convertField(params.hour);
  if (typeof hour !== "number") return hour;
  if (params.minute_pending === true) {
    return { action: "need_minute" };
  }
  if (hasError(params, "minute_index")) return raiseSource("minute_index");
  const minute = convertField(params.minute);
  if (typeof minute !== "number") return minute;
  const hourRange = rangeVerdict(hour, 23, "hour_range");
  if (hourRange) return hourRange;
  const minuteRange = rangeVerdict(minute, 59, "minute_range");
  if (minuteRange) return minuteRange;

  const local = asObj(params.local);
  let year = intField(local, "year");
  let month = intField(local, "month");
  let day = intField(local, "day");
  const curHour = intField(local, "hour");
  const curMinute = intField(local, "minute");
  const curSecond = intField(local, "second");
  const curMicro = intField(local, "microsecond");
  const fold = intField(local, "fold");
  if (
    year < 1 || year > 9999 || month < 1 || month > 12 ||
    day < 1 || day > daysInMonth(year, month) ||
    curHour < 0 || curHour > 23 || curMinute < 0 || curMinute > 59 ||
    curSecond < 0 || curSecond > 59 ||
    curMicro < 0 || curMicro > 999999 ||
    (fold !== 0 && fold !== 1)
  ) {
    return fail("bad_fact", "local wall-clock fact out of range");
  }
  // target (hour:minute:00.000000) <= current rolls
  // to tomorrow, exactly-at-target included.
  const reached =
    hour < curHour ||
    (hour === curHour &&
      (minute < curMinute ||
        (minute === curMinute && (curSecond > 0 || curMicro > 0)) ||
        minute === curMinute));
  if (reached) {
    day += 1;
    if (day > daysInMonth(year, month)) {
      day = 1;
      month += 1;
      if (month > 12) {
        month = 1;
        year += 1;
        if (year > 9999) {
          return {
            action: "raise_overflow",
            message_kind: "date_out_of_range",
          };
        }
      }
    }
  }
  // timedelta(days=1) resets fold; same-day
  // replace preserves it.
  return { year, month, day, hour, minute, fold: reached ? 0 : fold };
}

function jobKeyOp(params: Record<string, unknown>): Verdict {
  for (const source of ["date", "date_fields"]) {
    if (hasError(params, source)) return raiseSource(source);
  }
  const date = asObj(params.date);
  const year = intField(date, "year");
  const month = intField(date, "month");
  const day = intField(date, "day");
  if (
    year < 1 || year > 9999 || month < 1 || month > 12 ||
    day < 1 || day > daysInMonth(year, month)
  ) {
    return fail("bad_fact", "date fact out of range");
  }
  const pad = (n: number, w: number) => String(n).padStart(w, "0");
  return { suffix: `${pad(year, 4)}-${pad(month, 2)}-${pad(day, 2)}` };
}

function seedSourceOp(params: Record<string, unknown>): Verdict {
  if (hasError(params, "now_bool")) return raiseSource("now_bool");
  return { source: params.now_truthy === true ? "now" : "scheduler" };
}

export interface DailyRunRequest {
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

export function dispatchDailyRun(
  request: DailyRunRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.daily_run_space_id);
  switch (request.method) {
    case "next_run":
      return nextRunOp(params);
    case "job_key":
      return jobKeyOp(params);
    case "seed_source":
      return seedSourceOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown daily run method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DailyRunRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDailyRun(request),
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
