// Life study judgement core: the deterministic
// verdicts behind src/life/study.py -- add_card /
// due_queue / grade gates (Space gate, deck /
// front / back text gates with their length-slice
// limits, today date gate, quality gate, card
// presence gate, the SM-2 reps / interval / ease
// transition with its due-date computation, and
// due-queue row selection plus sort selection).
// The former Python judgement is deleted; this
// core is the ONE authority. It stores nothing
// and reads nothing -- Python keeps the probes
// and the JSON store execution as the data plane,
// staged in the legacy order (space, deck, front,
// back, day; space, day, due rows, sort; space,
// quality, day, card row, transition) and
// extracting typed facts only: probe outcomes,
// the sliced date text and numeric facts. Space,
// deck, front and back text never cross IPC;
// values and error text are rendered locally. A
// core outage fails closed: no verdict is
// fabricated either way. Cold path only: the
// life API study endpoints, never a render or
// request loop.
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
// source was not checked out or copied. The SM-2
// spacing rules themselves are the public SM-2
// algorithm as already implemented by JARVIS; no
// Anki (AGPL) / Moodle (GPL) / Kolibri code was
// copied or embedded.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own study
// guard, moved here verbatim. Quirks preserved:
// text is stripped before the empty gate and
// silently sliced to the per-field limit
// (never refused for length); the date text is
// sliced to ten characters before parsing, so a
// longer ISO datetime still parses by its date
// prefix, and the compact / ISO-week forms the
// legacy parser accepted still parse; a bool
// quality passes the int gate (bool is an int);
// a lapse never reads the stored reps/interval,
// a passing grade reads reps before interval and
// ease; Python round is half-even; Python max
// keeps the floor against NaN; probe errors
// captured by the adapter raise only where legacy
// raised them, in legacy order.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// caller's real Space envelope (an invalid Space
// claim travels under global_legacy so this core
// refuses it); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class LifeStudyCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "LifeStudyCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new LifeStudyCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(params: Record<string, unknown>): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail("bad_facts", "life study error_source is not a string");
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

function boolFact(
  params: Record<string, unknown>,
  key: string,
): boolean | null {
  const value = params[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail("bad_facts", `life study fact ${key} is not a boolean`);
  }
  return value;
}

function needBool(params: Record<string, unknown>, key: string): boolean {
  const value = boolFact(params, key);
  if (value === null) {
    return fail("bad_facts", `life study fact ${key} is missing`);
  }
  return value;
}

function spacePhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const kind = params.space_kind;
  if (kind === "ok") return { action: "proceed" };
  if (kind === "blank") return { action: "refuse_space" };
  return fail(
    "bad_facts",
    `life study space_kind is unknown: ${String(kind)}`,
  );
}

// Per-field length-slice limits live here, not in
// the adapter: the adapter sends the field name
// and the empty fact only, then slices locally
// to the limit this core returns.
const TEXT_LIMITS: Record<string, number> = {
  "deck": 100,
  "front": 1000,
  "back": 1000,
};

function textPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const field = params.field;
  if (typeof field !== "string" || !(field in TEXT_LIMITS)) {
    return fail(
      "bad_facts",
      `life study text field is unknown: ${String(field)}`,
    );
  }
  if (needBool(params, "empty")) {
    return { action: "refuse_text_empty" };
  }
  return { action: "proceed", limit: TEXT_LIMITS[field] };
}

// --- calendar (proleptic Gregorian, years 1-9999) ---

function isLeap(year: number): boolean {
  return year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
}

const MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];

function monthDays(year: number, month: number): number {
  return month === 2 && isLeap(year) ? 29 : MONTH_DAYS[month - 1];
}

// Days since 1970-01-01 (Howard Hinnant's
// days_from_civil); exact for years 1-9999.
function daysFromCivil(year: number, month: number, day: number): number {
  const y = month <= 2 ? year - 1 : year;
  const era = Math.floor(y / 400);
  const yoe = y - era * 400;
  const mp = month > 2 ? month - 3 : month + 9;
  const doy = Math.floor((153 * mp + 2) / 5) + day - 1;
  const doe = yoe * 365 + Math.floor(yoe / 4) - Math.floor(yoe / 100) + doy;
  return era * 146097 + doe - 719468;
}

function civilFromDays(z: number): [number, number, number] {
  const zz = z + 719468;
  const era = Math.floor(zz / 146097);
  const doe = zz - era * 146097;
  const yoe = Math.floor(
    (doe - Math.floor(doe / 1460) + Math.floor(doe / 36524)
      - Math.floor(doe / 146096)) / 365,
  );
  const y = yoe + era * 400;
  const doy = doe - (365 * yoe + Math.floor(yoe / 4) - Math.floor(yoe / 100));
  const mp = Math.floor((5 * doy + 2) / 153);
  const day = doy - Math.floor((153 * mp + 2) / 5) + 1;
  const month = mp < 10 ? mp + 3 : mp - 9;
  return [month <= 2 ? y + 1 : y, month, day];
}

// Python date ordinal bounds: 0001-01-01 .. 9999-12-31.
const MIN_DAYS = daysFromCivil(1, 1, 1);
const MAX_DAYS = daysFromCivil(9999, 12, 31);

function isoOf(year: number, month: number, day: number): string {
  const y = String(year).padStart(4, "0");
  const m = String(month).padStart(2, "0");
  const d = String(day).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function dayOk(year: number, month: number, day: number): Verdict {
  return {
    action: "day_ok", year, month, day, iso: isoOf(year, month, day),
  };
}

// The legacy parser (date.fromisoformat on the
// ten-character slice) accepts YYYY-MM-DD,
// YYYYMMDD, YYYY-Www-D and YYYY-Www (Monday).
// Anything else, an out-of-range component, or a
// week date landing outside years 1-9999 refuses.
function parseDay(sliced: string): Verdict {
  let match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(sliced)
    ?? /^(\d{4})(\d{2})(\d{2})$/.exec(sliced);
  if (match) {
    const year = Number(match[1]);
    const month = Number(match[2]);
    const day = Number(match[3]);
    if (year < 1 || month < 1 || month > 12
      || day < 1 || day > monthDays(year, month)) {
      return { action: "refuse_day" };
    }
    return dayOk(year, month, day);
  }
  match = /^(\d{4})-W(\d{2})(?:-(\d))?$/.exec(sliced);
  if (match) {
    const year = Number(match[1]);
    const week = Number(match[2]);
    const weekday = match[3] === undefined ? 1 : Number(match[3]);
    if (year < 1 || week < 1 || weekday < 1 || weekday > 7) {
      return { action: "refuse_day" };
    }
    // ISO weeks in year: 53 when Jan 1 is Thursday,
    // or Wednesday in a leap year; else 52.
    const jan1 = daysFromCivil(year, 1, 1);
    const jan1Weekday = ((jan1 + 3) % 7 + 7) % 7 + 1; // Mon=1..Sun=7
    const weeks = jan1Weekday === 4
      || (jan1Weekday === 3 && isLeap(year)) ? 53 : 52;
    if (week > weeks) return { action: "refuse_day" };
    // Monday of week 1 is the Monday of the week
    // containing Jan 4.
    const jan4 = daysFromCivil(year, 1, 4);
    const jan4Weekday = ((jan4 + 3) % 7 + 7) % 7 + 1;
    const monday = jan4 - (jan4Weekday - 1) + (week - 1) * 7
      + (weekday - 1);
    if (monday < MIN_DAYS || monday > MAX_DAYS) {
      return { action: "refuse_day" };
    }
    const [y, m, d] = civilFromDays(monday);
    return dayOk(y, m, d);
  }
  return { action: "refuse_day" };
}

function dayPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) {
    // A probe error the legacy parser caught
    // (ValueError / AttributeError) refuses as an
    // illegal date; anything else re-raises.
    return needBool(params, "caught")
      ? { action: "refuse_day" }
      : raiseVerdict(source);
  }
  const sliced = params.sliced;
  if (typeof sliced !== "string") {
    return fail("bad_facts", "life study sliced day is not a string");
  }
  return parseDay(sliced);
}

function qualityPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  if (!needBool(params, "is_int")) return { action: "refuse_quality" };
  return needBool(params, "in_range")
    ? { action: "proceed" }
    : { action: "refuse_quality" };
}

// --- SM-2 transition ---

// Numeric fact: kind int (value = decimal string,
// arbitrary precision), float (value = number,
// special = nan/inf/-inf when non-finite), bool
// (value = 0/1, stored JSON bool), or a corrupt
// stored kind (str/none/list/dict) with no value.
interface NumFact {
  kind: string;
  value: unknown;
  special: unknown;
}

function numFact(params: Record<string, unknown>, key: string): NumFact {
  const raw = asObj(params[key]);
  const kind = raw.kind;
  if (typeof kind !== "string" || !kind) {
    return fail("bad_facts", `life study numeric fact ${key} has no kind`);
  }
  return { kind, value: raw.value, special: raw.special ?? null };
}

function missingKey(fact: NumFact): string | null {
  return fact.kind.startsWith("missing:")
    ? fact.kind.slice("missing:".length)
    : null;
}

function isNumeric(fact: NumFact): boolean {
  return fact.kind === "int" || fact.kind === "float"
    || fact.kind === "bool";
}

// Float view of a numeric fact, Python int->float
// conversion semantics: an int too large to
// convert overflows instead of becoming Infinity.
function toFloat(fact: NumFact): number | null {
  if (fact.kind === "float") {
    if (fact.special === "nan") return NaN;
    if (fact.special === "inf") return Infinity;
    if (fact.special === "-inf") return -Infinity;
    return typeof fact.value === "number" ? fact.value : null;
  }
  if (fact.kind === "bool") return fact.value === 1 ? 1 : 0;
  if (fact.kind === "int") {
    if (typeof fact.value !== "string"
      || !/^-?\d+$/.test(fact.value)) return null;
    const asNumber = Number(BigInt(fact.value));
    if (!Number.isFinite(asNumber) && BigInt(fact.value) !== 0n) {
      return null; // overflow marker
    }
    return asNumber;
  }
  return null;
}

function floatFact(value: number): NumFact {
  if (Number.isNaN(value)) return { kind: "float", value: null, special: "nan" };
  if (value === Infinity) return { kind: "float", value: null, special: "inf" };
  if (value === -Infinity) return { kind: "float", value: null, special: "-inf" };
  return { kind: "float", value, special: null };
}

function intFact(value: bigint): NumFact {
  return { kind: "int", value: value.toString(), special: null };
}

// Python round(x) on a float: half-even, and
// OverflowError / ValueError on inf / nan.
function pyRound(value: number): bigint | Verdict {
  if (Number.isNaN(value)) {
    return { action: "raise_value", op: "round_nan" };
  }
  if (!Number.isFinite(value)) {
    return { action: "raise_overflow", op: "round_inf" };
  }
  const floor = Math.floor(value);
  const diff = value - floor;
  let rounded: number;
  if (diff > 0.5) rounded = floor + 1;
  else if (diff < 0.5) rounded = floor;
  else rounded = floor % 2 === 0 ? floor : floor + 1;
  return BigInt(rounded);
}

function transitionPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const quality = params.quality;
  const year = params.year;
  const month = params.month;
  const day = params.day;
  if (typeof quality !== "number" || !Number.isInteger(quality)
    || typeof year !== "number" || typeof month !== "number"
    || typeof day !== "number") {
    return fail("bad_facts", "life study transition facts are incomplete");
  }
  const reps = numFact(params, "reps");
  const interval = numFact(params, "interval");
  const ease = numFact(params, "ease");

  let newReps: NumFact;
  let newInterval: bigint;
  if (quality < 3) {
    // Lapse: stored reps/interval are overwritten
    // unread, whatever corrupt kind they hold.
    newReps = intFact(0n);
    newInterval = 1n;
  } else {
    const repsMissing = missingKey(reps);
    if (repsMissing !== null) {
      return { action: "raise_key", key: repsMissing };
    }
    if (!isNumeric(reps)) {
      return { action: "raise_type", op: "reps_add", kind: reps.kind };
    }
    // reps += 1 keeps the stored numeric type:
    // int/bool become int, float stays float.
    let repsAfter: number | bigint;
    if (reps.kind === "float") {
      const base = toFloat(reps);
      if (base === null) {
        return fail("bad_facts", "life study reps fact is malformed");
      }
      repsAfter = base + 1;
      newReps = floatFact(repsAfter);
    } else {
      const base = reps.kind === "bool"
        ? BigInt(reps.value === 1 ? 1 : 0)
        : BigInt(String(reps.value));
      repsAfter = base + 1n;
      newReps = intFact(repsAfter);
    }
    if (repsAfter === 1 || repsAfter === 1n) {
      newInterval = 1n;
    } else if (repsAfter === 2 || repsAfter === 2n) {
      newInterval = 6n;
    } else {
      const intervalMissing = missingKey(interval);
      if (intervalMissing !== null) {
        return { action: "raise_key", key: intervalMissing };
      }
      const easeMissingInMul = missingKey(ease);
      if (easeMissingInMul !== null) {
        return { action: "raise_key", key: easeMissingInMul };
      }
      if (!isNumeric(interval) || !isNumeric(ease)) {
        // Sequence repeat with an index-overflowing
        // count overflows before round() is reached.
        const sequence = interval.kind === "str"
          || interval.kind === "list" ? interval
          : ease.kind === "str" || ease.kind === "list" ? ease
          : null;
        const count = sequence === interval ? ease : interval;
        if (sequence !== null && count.kind === "int"
          && typeof count.value === "string") {
          const n = BigInt(count.value);
          if (n > 9223372036854775807n
            || n < -9223372036854775808n) {
            return { action: "raise_overflow", op: "repeat_index" };
          }
        }
        return {
          action: "raise_type", op: "interval_mul",
          kind: interval.kind, other: ease.kind,
        };
      }
      if (interval.kind !== "float" && ease.kind !== "float") {
        // int * int stays exact; round() is identity.
        const product = (interval.kind === "bool"
          ? BigInt(interval.value === 1 ? 1 : 0)
          : BigInt(String(interval.value)))
          * (ease.kind === "bool"
            ? BigInt(ease.value === 1 ? 1 : 0)
            : BigInt(String(ease.value)));
        newInterval = product > 1n ? product : 1n;
      } else {
        const intervalFloat = toFloat(interval);
        const easeFloat = toFloat(ease);
        if (intervalFloat === null || easeFloat === null) {
          return { action: "raise_overflow", op: "int_to_float" };
        }
        const rounded = pyRound(intervalFloat * easeFloat);
        if (typeof rounded !== "bigint") return rounded;
        newInterval = rounded > 1n ? rounded : 1n;
      }
    }
  }

  const easeMissing = missingKey(ease);
  if (easeMissing !== null) {
    return { action: "raise_key", key: easeMissing };
  }
  if (!isNumeric(ease)) {
    return { action: "raise_type", op: "ease_add", kind: ease.kind };
  }
  const easeFloat = toFloat(ease);
  if (easeFloat === null) {
    return { action: "raise_overflow", op: "int_to_float" };
  }
  const gap = 5 - quality;
  const easeRaw = easeFloat + 0.1 - gap * (0.08 + gap * 0.02);
  // Python max(1.3, x) keeps 1.3 against NaN.
  const newEase = easeRaw > 1.3 ? easeRaw : 1.3;

  const dueDays = daysFromCivil(year, month, day);
  // Interval is an int by construction; legacy
  // timedelta(days=interval) overflows in three
  // bands before the date addition itself does.
  if (newInterval > 2147483647n || newInterval < -2147483648n) {
    return { action: "raise_overflow", op: "due_c_int" };
  }
  if (newInterval > 999999999n || newInterval < -999999999n) {
    return {
      action: "raise_overflow", op: "due_timedelta",
      days: newInterval.toString(),
    };
  }
  if (newInterval > BigInt(MAX_DAYS - dueDays)
    || newInterval < BigInt(MIN_DAYS - dueDays)) {
    return { action: "raise_overflow", op: "due" };
  }
  const [dy, dm, dd] = civilFromDays(dueDays + Number(newInterval));
  return {
    action: "graded",
    reps: newReps,
    interval: intFact(newInterval),
    ease: floatFact(newEase),
    due: isoOf(dy, dm, dd),
  };
}

function judge(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  switch (phase) {
    case "space":
      return spacePhase(params);
    case "text":
      return textPhase(params);
    case "day":
      return dayPhase(params);
    case "quality":
      return qualityPhase(params);
    case "card_row": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return needBool(params, "found")
        ? { action: "proceed" }
        : { action: "refuse_card_missing" };
    }
    case "due_row": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return needBool(params, "selected")
        ? { action: "include" }
        : { action: "exclude" };
    }
    case "due_sort": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return { action: "sort_due_deck" };
    }
    case "transition":
      return transitionPhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown life study phase: ${String(phase)}`,
      );
  }
}

export interface LifeStudyRequest {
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

export function dispatchLifeStudy(
  request: LifeStudyRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.life_study_space_id);
  switch (request.method) {
    case "add_card":
    case "due_queue":
    case "grade":
      return judge(params);
    default:
      return fail(
        "unknown_method",
        `unknown life study method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as LifeStudyRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchLifeStudy(request),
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
