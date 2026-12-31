// Reminder settings judgement core: the deterministic
// verdicts behind ReminderService.settings /
// update_settings in src/tasks/reminders.py -- the
// validation step order (plan), quiet_enabled truthy
// word table, _setting_minutes int conversion + range,
// _parse_hhmm format + valid-time range, _hhmm
// formatting, missed_threshold_hours float range +
// Python round-to-minutes, unknown-key rejection,
// dual-source overwrite order (HH:MM then minutes,
// minutes then hours, executed step by step), the
// settings shape (missed hours round(threshold/60, 2)
// and quiet_text choice) and the noop/updated
// outcome. The former Python judgement in
// reminders.py is deleted; this core is the ONE
// authority. It stores nothing and reads nothing --
// Python keeps the SQLite settings store, audit,
// scheduler and notification data plane, passing
// typed facts only (conversion outcomes, numeric
// facts, normalized switch word, key allowed-index
// probes); setting key names and raw values never
// cross, they are refilled locally for error text.
// A probe exception is re-raised locally from the
// source this core selects in the old evaluation
// order (the adapter executes the plan steps this
// core returns, one verdict per step, so later
// probes never run after an earlier rejection).
// Cold path (settings read/write, snooze / missed /
// dispatch config read); a core outage fails closed
// and no settings verdict is fabricated.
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
// verbatim. Quirks preserved: quiet_enabled bool
// wins before word tables; a falsy word stores "0"
// before the truthy table is consulted; None means
// skip for every update field; HH:MM is applied
// before the minutes source so minutes win, and
// missed minutes before missed hours so hours win;
// int() truncation of float minutes and int()
// parsing of stored strings keep Python conversion
// outcomes as facts; round() is Python half-even
// (missed hours to minutes, threshold to hours);
// _hhmm keeps Python floor-division formatting for
// negative minutes. Narrowing registered:
// non-standard operands (evil __int__/__float__/
// __str__/__bool__/mapping probes) keep their
// Python probes locally and this core selects the
// error source / verdict for the extracted facts;
// setting key names stay Python-side identifiers.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (reminder settings are
// owner-global; no Space data crosses); a payload
// claiming a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ReminderSettingsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ReminderSettingsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ReminderSettingsCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

const TRUTHY = new Set(["1", "true", "yes", "on", "enabled"]);
const FALSY = new Set(["0", "false", "no", "off", "disabled"]);
// Allowed update keys in adapter index order; the
// sorted order below is Python sorted(allowed) as
// indices into that order.
const ALLOWED_SORTED = [6, 5, 0, 2, 4, 1, 3, 7];

function factValue(fact: Record<string, unknown>): bigint | null {
  return typeof fact.value === "string" ? BigInt(fact.value) : null;
}

function settingMinutesOp(params: Record<string, unknown>): Verdict {
  const fact = asObj(params.fact);
  if (fact.error === "other") return { action: "raise", source: "int" };
  if (fact.error) return { action: "raise_int" };
  const value = factValue(fact);
  if (value === null) return fail("bad_fact", "minutes fact missing");
  const minimum = BigInt(params.minimum as number);
  const maximum = BigInt(params.maximum as number);
  if (value < minimum || value > maximum) {
    return { action: "raise_range", value: value.toString() };
  }
  return { action: "ok", value: Number(value) };
}

function parseHhmmOp(params: Record<string, unknown>): Verdict {
  if (params.parts !== 2) return { action: "raise_format" };
  const hourFact = asObj(params.hour);
  const minuteFact = asObj(params.minute);
  if (hourFact.error === "other") {
    return { action: "raise", source: "hour_int" };
  }
  if (hourFact.error) return { action: "raise_format" };
  if (minuteFact.error === "other") {
    return { action: "raise", source: "minute_int" };
  }
  if (minuteFact.error) return { action: "raise_format" };
  const hour = factValue(hourFact);
  const minute = factValue(minuteFact);
  if (hour === null || minute === null) {
    return fail("bad_fact", "hhmm fact missing");
  }
  if (hour < 0n || hour > 23n || minute < 0n || minute > 59n) {
    return { action: "raise_invalid" };
  }
  return { action: "ok", value: Number(hour * 60n + minute) };
}

function pad2(value: bigint): string {
  // Python f"{value:02d}": width includes the sign.
  const text = value.toString();
  if (text.startsWith("-")) return text;
  return text.length >= 2 ? text : `0${text}`;
}

function hhmmText(minutes: bigint): string {
  // Python floor division / modulo (remainder >= 0).
  let hour = minutes / 60n;
  let minute = minutes % 60n;
  if (minute < 0n) {
    minute += 60n;
    hour -= 1n;
  }
  return `${pad2(hour)}:${pad2(minute)}`;
}

function hhmmOp(params: Record<string, unknown>): Verdict {
  const fact = asObj(params.fact);
  if (fact.error) return { action: "raise", source: "int" };
  const value = factValue(fact);
  if (value === null) return fail("bad_fact", "hhmm fact missing");
  return { action: "ok", text: hhmmText(value) };
}

function truthyOp(params: Record<string, unknown>): Verdict {
  return { value: TRUTHY.has(String(params.normalized ?? "")) };
}

function quietEnabledOp(params: Record<string, unknown>): Verdict {
  if (params.present !== true) return { action: "skip" };
  if (params.is_bool === true) {
    return { action: "set", value: params.bool_value ? "1" : "0" };
  }
  const normalized = String(params.normalized ?? "");
  if (FALSY.has(normalized)) return { action: "set", value: "0" };
  // Old order re-probes str(value or "") for the
  // truthy table only after the falsy table misses;
  // the adapter probes again and asks "truthy".
  return { action: "check_truthy" };
}

function unknownOp(params: Record<string, unknown>): Verdict {
  const indices = Array.isArray(params.allowed_index)
    ? params.allowed_index
    : [];
  const unknown: number[] = [];
  indices.forEach((allowed, index) => {
    if (allowed === -1) unknown.push(index);
  });
  if (unknown.length === 0) return { action: "ok" };
  return {
    action: "error",
    unknown,
    allowed_sorted: ALLOWED_SORTED,
  };
}

// Python round(x) with no ndigits: half-even on the
// exact binary value. The fractional part of a
// double in this range is exact, so the .5 compare
// is exact too.
function pyRoundInt(value: number): number {
  const floor = Math.floor(value);
  const frac = value - floor;
  if (frac > 0.5) return floor + 1;
  if (frac < 0.5) return floor;
  return floor % 2 === 0 ? floor : floor + 1;
}

function missedHoursOp(params: Record<string, unknown>): Verdict {
  const fact = asObj(params.fact);
  if (fact.error === "other") return { action: "raise", source: "float" };
  if (fact.error) return { action: "raise_float" };
  let hours: number;
  if (fact.special === "nan") hours = NaN;
  else if (fact.special === "inf") hours = Infinity;
  else if (fact.special === "-inf") hours = -Infinity;
  else hours = fact.value as number;
  if (!(hours > 0 && hours <= 7 * 24)) return { action: "raise_range" };
  return { action: "ok", value: Math.max(1, pyRoundInt(hours * 60)) };
}

function shapeOp(params: Record<string, unknown>): Verdict {
  const quietEnabled = params.quiet_enabled === true;
  const start = params.start as number;
  const end = params.end as number;
  const threshold = params.threshold as number;
  const snooze = params.snooze as number;
  const quietStart = hhmmText(BigInt(start));
  const quietEnd = hhmmText(BigInt(end));
  // Python round(threshold / 60, 2): threshold is an
  // int in [1, 10080]; cents = round(threshold*5/3)
  // never ties (fraction 0, 1/3 or 2/3), so integer
  // arithmetic is exact.
  const centsNum = threshold * 5;
  const cents = Math.floor(centsNum / 3) + (centsNum % 3 === 2 ? 1 : 0);
  return {
    quiet_enabled: quietEnabled,
    quiet_start: quietStart,
    quiet_end: quietEnd,
    quiet_start_minutes: start,
    quiet_end_minutes: end,
    missed_threshold_minutes: threshold,
    missed_threshold_hours: cents / 100,
    snooze_minutes: snooze,
    quiet_text: quietEnabled
      ? `勿扰 ${quietStart}–${quietEnd}`
      : "勿扰已关闭",
  };
}

export interface ReminderSettingsRequest {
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

export function dispatchReminderSettings(
  request: ReminderSettingsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.reminder_settings_space_id);
  switch (request.method) {
    case "settings_plan":
      return {
        steps: [
          "quiet_enabled", "quiet_start", "quiet_end",
          "threshold", "snooze", "shape",
        ],
      };
    case "update_plan":
      return {
        steps: [
          "unknown", "quiet_enabled", "quiet_start", "quiet_end",
          "quiet_start_minutes", "quiet_end_minutes",
          "missed_threshold_minutes", "missed_threshold_hours",
          "snooze_minutes", "outcome",
        ],
      };
    case "setting_minutes":
      return settingMinutesOp(params);
    case "parse_hhmm":
      return parseHhmmOp(params);
    case "hhmm":
      return hhmmOp(params);
    case "truthy":
      return truthyOp(params);
    case "quiet_enabled":
      return quietEnabledOp(params);
    case "unknown":
      return unknownOp(params);
    case "missed_hours":
      return missedHoursOp(params);
    case "shape":
      return shapeOp(params);
    case "outcome":
      return {
        action: (params.updates as number) > 0 ? "updated" : "noop",
      };
    default:
      return fail(
        "unknown_method",
        `unknown reminder settings method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ReminderSettingsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchReminderSettings(request),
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
