// Routines schedule core: preset <-> cron, schedule description,
// one-shot/mixed classification, interval amounts, uneven-interval
// phase anchoring, dispatch-delay judgement and dispatch judgement
// (missed-run / execution-window / weekday-condition).
//
// Upstream provenance: ported from Rakazo (Apache-2.0, commit
// 1cf4ae3349e602973d8212eb30edb941a26698b3)
// packages/core/src/routines/schedule.ts,
// packages/core/src/routines/routine-dispatch.ts and the wallTime /
// instantOfWallTime / validTimezoneOrUtc primitives of
// packages/core/src/primitives/time.ts. See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// Deviations, registered not hidden:
// - Calendar cron matching (upstream nextCronDate/cronRunsAfter/
//   nextCronDateAcross*) is NOT ported: upstream delegates it to the
//   croner package, and this sidecar is zero-third-party-dependency
//   (sidecar/package.json, packaging/dual-engine-manifest.json).
//   Python keeps calendar matching on croniter (MIT, already adopted
//   with DST fold evidence); this core is the single authority for
//   preset/format/classification/interval-phase judgement, which
//   Python no longer reimplements. nextUnevenRoutineRunDate returns
//   null for even/calendar schedules instead of a calendar match.
// - zoneOffset reads zone fields via Intl.DateTimeFormat instead of
//   croner's CronDate; the wallTime/instantOfWallTime algorithm is
//   upstream's unchanged.
// - Dispatch judgement (missed_run / execution_window /
//   condition_allows, dual-engine fourth batch): the decision rules
//   are JARVIS's own (missed <= 1.5 intervals catch up once, else
//   skip; [start, end) local window, equal = all day, start > end
//   crosses midnight, bad window/timezone data treated as in-window
//   with the reason surfaced; weekday/weekend condition, bad zone
//   falls back to UTC), moved here so schedule/dispatch judgement
//   has ONE authority in the Rakazo dispatch form above; the Python
//   copies were deleted. Calendar interval length still comes from
//   croniter as a snapshot input (see calendar deviation above).
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling; envelope/params mismatch refuses).

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const DAY_MS = 86_400_000;

const zoneFormatters = new Map<string, Intl.DateTimeFormat>();

function zoneFormatter(zone: string): Intl.DateTimeFormat {
  let formatter = zoneFormatters.get(zone);
  if (!formatter) {
    formatter = new Intl.DateTimeFormat("en-US", {
      timeZone: zone,
      hourCycle: "h23",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });
    zoneFormatters.set(zone, formatter);
  }
  return formatter;
}

function zoneOffset(instant: number, zone: string): number {
  const parts: Record<string, number> = {};
  for (const part of zoneFormatter(zone).formatToParts(new Date(instant))) {
    if (part.type !== "literal") parts[part.type] = Number(part.value);
  }
  const wall = Date.UTC(
    parts.year ?? 1970,
    (parts.month ?? 1) - 1,
    parts.day ?? 1,
    parts.hour ?? 0,
    parts.minute ?? 0,
    parts.second ?? 0,
  );
  return wall - Math.floor(instant / 1000) * 1000;
}

/** The zone's wall-clock reading of `instant`, as the UTC timestamp that shows the same fields. */
export function wallTime(instant: number, zone: string): number {
  return instant + zoneOffset(instant, zone);
}

/**
 * The instant `zone` shows a wall-clock reading (as wallTime returns it). A reading that clocks
 * going back repeat is its first occurrence; one that clocks going forward skip is the end of
 * the gap, so a schedule in the gap runs once, as soon as the clocks have moved.
 */
export function instantOfWallTime(wall: number, zone: string): number {
  // A day either side is beyond any clock change that could affect this reading.
  const before = wall - zoneOffset(wall - DAY_MS, zone);
  const after = wall - zoneOffset(wall + DAY_MS, zone);
  let earlier = Math.min(before, after);
  let later = Math.max(before, after);
  if (wallTime(earlier, zone) === wall) return earlier;
  if (wallTime(later, zone) === wall) return later;
  const offsetBeforeGap = zoneOffset(earlier, zone);
  while (later - earlier > 1) {
    const middle = Math.floor((earlier + later) / 2);
    if (zoneOffset(middle, zone) === offsetBeforeGap) earlier = middle;
    else later = middle;
  }
  return later;
}

export function validTimezoneOrUtc(timezone: string): string {
  try {
    new Intl.DateTimeFormat("en-US", { timeZone: timezone }).format();
    return timezone;
  } catch {
    return "UTC";
  }
}

const WEEKDAYS = "1-5";
const WEEKDAY_NAMES = [
  "Sunday",
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
] as const;
// Monday first, so Friday to Sunday reads as one run.
const WEEK_ORDER = [1, 2, 3, 4, 5, 6, 0];

export const ONCE_ROUTINE_CRON = "@once";

export function isOneShotRoutineCron(cron: string): boolean {
  return cron.trim() === ONCE_ROUTINE_CRON;
}

export function isOneShotRoutineCrons(crons: string[]): boolean {
  return crons.length === 1 && isOneShotRoutineCron(crons[0] ?? "");
}

// True when @once is combined with any other schedule — never valid, since
// the one-shot slot has no "next run" to compute and would sit inert
// forever. Callers that persist crons must reject this rather than let
// isOneShotRoutineCrons quietly classify the array as recurring.
export function hasMixedOneShotSchedule(crons: string[]): boolean {
  return crons.length > 1 && crons.some(isOneShotRoutineCron);
}

export const CRON_FREQS = [
  "Every hour",
  "Every day",
  "Weekdays",
  "Every week",
  "Every month",
  "Interval",
  "Advanced",
] as const;

export type CronFreq = (typeof CRON_FREQS)[number];

/** How schedule menus name each frequency; a fixed day goes in the label. */
export const CRON_FREQ_LABELS: Record<CronFreq, string> = {
  "Every hour": "Every hour",
  "Every day": "Every day",
  Weekdays: "Weekdays",
  "Every week": "Every Monday",
  "Every month": "Monthly on the 1st",
  Interval: "Interval",
  Advanced: "Advanced",
};
export type CronUnit = "minutes" | "hours" | "days";

export type CronPreset = {
  freq: CronFreq;
  n: number;
  unit: CronUnit;
  time: string;
  cron: string;
};

export type CronPresetInput = {
  freq: CronFreq;
  n?: number;
  unit?: CronUnit;
  time?: string;
  cron?: string;
};

export function defaultCronPreset(): CronPreset {
  return { freq: "Every day", n: 3, unit: "minutes", time: "9:00 AM", cron: "" };
}

export const ROUTINE_SCHEDULE_TIMES = [
  "6:00 AM",
  "7:00 AM",
  "8:00 AM",
  "9:00 AM",
  "12:00 PM",
  "3:00 PM",
  "6:00 PM",
  "9:00 PM",
] as const;

export function routineScheduleUsesTime(frequency: CronFreq): boolean {
  return frequency !== "Every hour" && frequency !== "Interval" && frequency !== "Advanced";
}

const INTERVAL_AMOUNTS = [1, 2, 3, 5, 10, 15, 30, 45];
export const CRON_INTERVAL_MAX: Record<CronUnit, number> = { minutes: 59, hours: 23, days: 31 };

// Cron steps cannot exceed the field's range, so offer only amounts that fit.
export function cronIntervalAmounts(unit: CronUnit, current?: number): number[] {
  const amounts = INTERVAL_AMOUNTS.filter((n) => n <= CRON_INTERVAL_MAX[unit]);
  if (current === undefined || current > CRON_INTERVAL_MAX[unit] || amounts.includes(current)) {
    return amounts;
  }
  return [...amounts, current].sort((a, b) => a - b);
}

export function clampIntervalAmount(n: number, unit: CronUnit): number {
  if (n <= CRON_INTERVAL_MAX[unit]) return n;
  return cronIntervalAmounts(unit).at(-1) ?? 1;
}

export function cronFromPreset(input: CronPresetInput): string {
  const advancedCron = input.cron?.trim();
  if (input.freq === "Advanced") {
    if (advancedCron && isOneShotRoutineCron(advancedCron)) return ONCE_ROUTINE_CRON;
    return advancedCron || "*/3 * * * *";
  }
  if (input.freq === "Every hour") return "0 * * * *";
  if (input.freq === "Interval") {
    const n = Number.isFinite(input.n) && (input.n ?? 0) > 0 ? (input.n as number) : 5;
    if (input.unit === "days") return `0 0 */${n} * *`;
    if (input.unit === "hours") return `0 */${n} * * *`;
    return `*/${n} * * * *`;
  }
  const { hour, minute } = parseClock(input.time ?? "9:00 AM");
  if (input.freq === "Weekdays") return `${minute} ${hour} * * ${WEEKDAYS}`;
  if (input.freq === "Every week") return `${minute} ${hour} * * 1`;
  if (input.freq === "Every month") return `${minute} ${hour} 1 * *`;
  return `${minute} ${hour} * * *`;
}

export function presetFromCron(cron: string): CronPreset {
  const base = defaultCronPreset();
  const trimmed = cron.trim();
  if (isOneShotRoutineCron(trimmed)) {
    return { ...base, freq: "Advanced", cron: ONCE_ROUTINE_CRON };
  }
  const parts = trimmed.split(/\s+/);
  if (parts.length < 5) {
    return { ...base, freq: "Advanced", cron: trimmed };
  }
  const minute = parts[0] ?? "*";
  const hour = parts[1] ?? "*";
  const day = parts[2] ?? "*";
  const month = parts[3] ?? "*";
  const dow = parts[4] ?? "*";
  if (month !== "*") {
    return { ...base, freq: "Advanced", cron: trimmed };
  }

  const minuteStep = stepValue(minute);
  const hourStep = stepValue(hour);
  const dayStep = stepValue(day);

  if (minute === "0" && hour === "*" && day === "*" && dow === "*") {
    return { ...base, freq: "Every hour" };
  }
  if (minuteStep && hour === "*" && day === "*" && dow === "*") {
    return { ...base, freq: "Interval", n: minuteStep, unit: "minutes" };
  }
  if (minute === "0" && hourStep && day === "*" && dow === "*") {
    return { ...base, freq: "Interval", n: hourStep, unit: "hours" };
  }
  if (minute === "0" && hour === "0" && dayStep && dow === "*") {
    return { ...base, freq: "Interval", n: dayStep, unit: "days" };
  }
  if (!isCronClock(minute, hour)) {
    return { ...base, freq: "Advanced", cron: trimmed };
  }

  const time = formatClock(Number(hour), Number(minute));
  if (day === "*" && dow === WEEKDAYS) {
    return { ...base, freq: "Weekdays", time };
  }
  if (day === "*" && dow === "1") {
    return { ...base, freq: "Every week", time };
  }
  if (day === "1" && dow === "*") {
    return { ...base, freq: "Every month", time };
  }
  if (day === "*" && dow === "*") {
    return { ...base, freq: "Every day", time };
  }
  return { ...base, freq: "Advanced", cron: trimmed };
}

const CRON_UNIT_SINGULAR: Record<CronUnit, string> = {
  minutes: "minute",
  hours: "hour",
  days: "day",
};

// The words formatCron puts on screen, so translated surfaces can supply
// their own (web via Lingui, mobile via its catalog). Functions own the
// language-specific grammar — plural forms, ordinals, word order — while the
// schedule parsing stays here.
export type CronLabels = {
  oneTime: string;
  everyHour: string;
  cron: string;
  everyDay: string;
  weekdays: string;
  weekends: string;
  everyMonday: string;
  monthly: string;
  /** Seven names, index 0 = Sunday. */
  weekdayNames: readonly string[];
  interval(n: number, unit: CronUnit): { lead: string; detail: string };
  atTime(time: string): string;
  /** Several times of day, in order; without it such schedules keep the cron fallback. */
  atTimes?(times: readonly string[]): string;
  /** The monthly preset always runs on the 1st, so it gets its own phrase. */
  onThe1stAt(time: string): string;
  onDayAt(day: number, time: string): string;
  hourAtMinute(minute: number): string;
  /** Every few hours at a fixed minute; without it such schedules keep the cron fallback. */
  hoursAtMinute?(hours: number, minute: number): string;
  daySpan(fromName: string, toName: string): string;
  everyDays(names: string[]): string;
};

export const ENGLISH_CRON_LABELS: CronLabels = {
  oneTime: "One-time",
  everyHour: "Every hour",
  cron: "Cron",
  everyDay: "Every day",
  weekdays: "Weekdays",
  weekends: "Weekends",
  everyMonday: "Every Monday",
  monthly: "Monthly",
  weekdayNames: WEEKDAY_NAMES,
  interval: (n, unit) => ({
    lead: "Every",
    detail: `${n} ${n === 1 ? CRON_UNIT_SINGULAR[unit] : unit}`,
  }),
  atTime: (time) => `at ${time}`,
  atTimes: (times) => `at ${times.slice(0, -1).join(", ")} and ${times.at(-1)}`,
  onThe1stAt: (time) => `on the 1st at ${time}`,
  onDayAt: (day, time) => `on the ${ordinal(day)} at ${time}`,
  hourAtMinute: (minute) => `Every hour at :${String(minute).padStart(2, "0")}`,
  hoursAtMinute: (hours, minute) => `Every ${hours} hours at :${String(minute).padStart(2, "0")}`,
  daySpan: (fromName, toName) => `${fromName} to ${toName}`,
  everyDays: (names) =>
    names.length === 1
      ? `Every ${names[0]}`
      : `Every ${names.slice(0, -1).join(", ")} and ${names.at(-1)}`,
};

// Russian nouns after an amount take one of three case forms; the lead word
// also agrees with the unit's gender. Shared so web and mobile agree.
export function russianPluralForm(value: number, one: string, few: string, many: string): string {
  const absolute = Math.abs(value);
  const mod10 = absolute % 10;
  const mod100 = absolute % 100;
  if (mod10 === 1 && mod100 !== 11) return one;
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 10 || mod100 >= 20)) return few;
  return many;
}

export function russianIntervalUnit(value: number, unit: CronUnit): string {
  switch (unit) {
    case "minutes":
      return russianPluralForm(value, "минуту", "минуты", "минут");
    case "hours":
      return russianPluralForm(value, "час", "часа", "часов");
    case "days":
      return russianPluralForm(value, "день", "дня", "дней");
    default:
      return unit;
  }
}

export function russianInterval(value: number, unit: CronUnit): { lead: string; detail: string } {
  const lead = value === 1 ? (unit === "minutes" ? "Каждую" : "Каждый") : "Каждые";
  return {
    lead,
    detail:
      value === 1
        ? russianIntervalUnit(value, unit)
        : `${value} ${russianIntervalUnit(value, unit)}`,
  };
}

/** Polish cardinal categories without depending on Intl.PluralRules on native runtimes. */
export function polishPluralCategory(count: number): "one" | "few" | "many" | "other" {
  const absolute = Math.abs(count);
  if (!Number.isInteger(absolute)) return "other";
  if (absolute === 1) return "one";
  const mod10 = absolute % 10;
  const mod100 = absolute % 100;
  return mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14) ? "few" : "many";
}

/** Polish intervals use the accusative singular and counted plural case forms. */
export function polishInterval(value: number, unit: CronUnit): { lead: string; detail: string } {
  const forms = {
    minutes: { one: "minutę", few: "minuty", many: "minut", other: "minuty" },
    hours: { one: "godzinę", few: "godziny", many: "godzin", other: "godziny" },
    days: { one: "dzień", few: "dni", many: "dni", other: "dnia" },
  } as const;
  const form = forms[unit][polishPluralCategory(value)];
  return { lead: "Co", detail: value === 1 ? form : `${value} ${form}` };
}

export function describeCronPreset(
  preset: CronPreset,
  labels: CronLabels = ENGLISH_CRON_LABELS,
): { lead: string; detail: string } {
  if (preset.freq === "Interval") {
    return labels.interval(preset.n, preset.unit);
  }
  if (preset.freq === "Every hour") {
    return { lead: labels.everyHour, detail: "" };
  }
  if (preset.freq === "Advanced") {
    return { lead: labels.cron, detail: preset.cron || "*/3 * * * *" };
  }
  if (preset.freq === "Weekdays") {
    return { lead: labels.weekdays, detail: labels.atTime(preset.time) };
  }
  if (preset.freq === "Every week") {
    return { lead: labels.everyMonday, detail: labels.atTime(preset.time) };
  }
  if (preset.freq === "Every month") {
    return { lead: labels.monthly, detail: labels.onThe1stAt(preset.time) };
  }
  return { lead: labels.everyDay, detail: labels.atTime(preset.time) };
}

export function formatSchedule(
  preset: CronPreset,
  labels: CronLabels = ENGLISH_CRON_LABELS,
): string {
  const { lead, detail } = describeCronPreset(preset, labels);
  return [lead, detail].filter(Boolean).join(" ");
}

export function formatCron(cron: string, labels: CronLabels = ENGLISH_CRON_LABELS): string {
  if (isOneShotRoutineCron(cron)) return labels.oneTime;
  return describeCronFields(cron, labels) ?? formatSchedule(presetFromCron(cron), labels);
}

// Shapes the editor presets can't represent (they open as "Advanced"), so
// lists and pickers still read as a sentence. Anything else returns null and
// keeps the "Cron …" fallback.
function describeCronFields(cron: string, labels: CronLabels): string | null {
  const [minute = "", hour = "", day = "", month = "", dow = "", ...rest] = cron
    .trim()
    .split(/\s+/);
  const m = Number(minute);
  if (rest.length > 0 || month !== "*" || !isInt(minute) || m > 59) return null;
  if (hour === "*" && day === "*" && dow === "*") {
    return m >= 1 ? labels.hourAtMinute(m) : null;
  }
  // Only steps that divide the day repeat evenly; "*/5" restarts at midnight after four hours.
  const step = stepValue(hour);
  if (step && day === "*" && dow === "*") {
    return labels.hoursAtMinute && step >= 2 && step < 24 && 24 % step === 0 && m >= 1
      ? labels.hoursAtMinute(step, m)
      : null;
  }
  if (day === "*") {
    const hours = cronHours(hour);
    const firstHour = hours?.[0];
    if (!hours || firstHour === undefined) return null;
    const days = dow === "*" ? undefined : cronWeekdays(dow);
    if (days === null) return null;
    const lead = days ? describeWeekdays(days, labels) : labels.everyDay;
    const detail =
      hours.length === 1
        ? labels.atTime(formatClock(firstHour, m))
        : labels.atTimes?.(hours.map((h) => formatClock(h, m)));
    if (detail === undefined) return null;
    return days ? `${lead} ${detail}` : [lead, detail].filter(Boolean).join(" ");
  }
  if (
    dow === "*" &&
    isInt(day) &&
    Number(day) >= 1 &&
    Number(day) <= 31 &&
    isCronClock(minute, hour)
  ) {
    return `${labels.monthly} ${labels.onDayAt(Number(day), formatClock(Number(hour), m))}`;
  }
  return null;
}

function cronHours(field: string): number[] | null {
  const hours = new Set<number>();
  for (const part of field.split(",")) {
    const hour = Number(part);
    if (!isInt(part) || hour > 23) return null;
    hours.add(hour);
  }
  return [...hours].sort((a, b) => a - b);
}

// The day-of-week field as a set of days (0 = Sunday) from single days, lists
// and ranges. Cron also aliases Sunday as 7. Steps and names return null.
function cronWeekdays(field: string): Set<number> | null {
  const days = new Set<number>();
  for (const part of field.split(",")) {
    const match = /^(\d+)(?:-(\d+))?$/.exec(part);
    if (!match) return null;
    const from = Number(match[1]);
    const to = match[2] === undefined ? from : Number(match[2]);
    if (from > to || to > 7) return null;
    for (let d = from; d <= to; d++) days.add(d % 7);
  }
  return days;
}

function describeWeekdays(days: Set<number>, labels: CronLabels): string {
  if (days.size === 7) return labels.everyDay;
  if (days.size === 5 && !days.has(0) && !days.has(6)) return labels.weekdays;
  if (days.size === 2 && days.has(0) && days.has(6)) return labels.weekends;
  const ordered = WEEK_ORDER.filter((d) => days.has(d));
  const names = ordered.map((d) => labels.weekdayNames[d] ?? WEEKDAY_NAMES[d] ?? "");
  const span = WEEK_ORDER.indexOf(ordered.at(-1) ?? 0) - WEEK_ORDER.indexOf(ordered[0] ?? 0);
  if (names.length >= 3 && span === names.length - 1) {
    return labels.daySpan(names[0] ?? "", names.at(-1) ?? "");
  }
  return labels.everyDays(names);
}

function ordinal(n: number): string {
  if (n >= 11 && n <= 13) return `${n}th`;
  return `${n}${["th", "st", "nd", "rd"][n % 10] ?? "th"}`;
}

/** The preset of an interval step that recurs from the scheduled fire, or undefined. */
export function unevenInterval(cron: string): CronPreset | undefined {
  const preset = presetFromCron(cron);
  if (
    cron.trim().split(/\s+/).length !== 5 ||
    preset.freq !== "Interval" ||
    preset.n > CRON_INTERVAL_MAX[preset.unit] ||
    (preset.unit === "minutes" && 60 % preset.n === 0) ||
    (preset.unit === "hours" && 24 % preset.n === 0) ||
    (preset.unit === "days" && preset.n === 1)
  ) {
    return undefined;
  }
  return preset;
}

/** The first time after `from` that is a whole number of `days` from `anchor`, before or after it. */
export function nextDayIntervalDate(
  days: number,
  anchor: Date,
  from: Date,
  timezone = "UTC",
): Date {
  const zone = validTimezoneOrUtc(timezone);
  const startOfDay = (wall: number) => Math.floor(wall / DAY_MS) * DAY_MS;
  const anchorWall = wallTime(anchor.getTime(), zone);
  const anchorDay = startOfDay(anchorWall);
  // Day intervals are written for midnight. A run that a clock change moved off midnight still
  // counts from it, so later runs return there; any other anchor keeps its own time of day.
  const timeOfDay =
    instantOfWallTime(anchorDay, zone) === anchor.getTime() ? 0 : anchorWall - anchorDay;
  const gap = days * DAY_MS;
  const fromDay = startOfDay(wallTime(from.getTime(), zone));
  for (let steps = Math.floor((fromDay - anchorDay) / gap); ; steps++) {
    const next = instantOfWallTime(anchorDay + steps * gap + timeOfDay, zone);
    if (next > from.getTime()) return new Date(next);
  }
}

function parseClock(time: string): { hour: number; minute: number } {
  const [rawH, rest] = time.split(":");
  const minute = Number((rest ?? "00").slice(0, 2));
  let hour = Number(rawH);
  if (/pm/i.test(time) && hour < 12) hour += 12;
  if (/am/i.test(time) && hour === 12) hour = 0;
  return { hour, minute };
}

/**
 * A schedule time ("9:00 PM") the way `locale` writes clock times ("21:00"). Presets keep
 * the English form as their value.
 */
export function localizedClock(time: string, locale: string): string {
  if (!/^\d{1,2}:\d{2}(?:\s[AP]M)?$/i.test(time)) return time;
  const { hour, minute } = parseClock(time);
  const rawHour = Number(time.split(":")[0]);
  if (minute > 59 || hour > 23 || (/[AP]M/i.test(time) && (rawHour < 1 || rawHour > 12)))
    return time;
  try {
    return new Intl.DateTimeFormat(locale, { hour: "numeric", minute: "2-digit" }).format(
      new Date(2000, 0, 1, hour, minute),
    );
  } catch {
    return time;
  }
}

function formatClock(hour: number, minute: number): string {
  const period = hour >= 12 ? "PM" : "AM";
  const h12 = hour % 12 === 0 ? 12 : hour % 12;
  return `${h12}:${String(minute).padStart(2, "0")} ${period}`;
}

function stepValue(expr: string): number | null {
  const match = /^\*\/(\d+)$/.exec(expr);
  if (!match) return null;
  const n = Number(match[1]);
  return Number.isFinite(n) && n > 0 ? n : null;
}

function isInt(expr: string): boolean {
  return /^\d+$/.test(expr);
}

function isCronClock(minute: string, hour: string): boolean {
  return isInt(minute) && Number(minute) <= 59 && isInt(hour) && Number(hour) <= 23;
}

/**
 * Uneven interval steps recur from the scheduled fire instead of resetting at
 * cron field boundaries (upstream nextRoutineRunDate). Returns null for
 * even/calendar schedules: calendar matching stays with the caller's cron
 * engine (see header), it is not reimplemented here.
 */
export function nextUnevenRoutineRunDate(
  cron: string,
  anchor: Date,
  now: Date,
  timezone = "UTC",
): Date | null {
  const from = new Date(Math.max(anchor.getTime(), now.getTime()));
  const preset = unevenInterval(cron);
  if (!preset) return null;
  if (preset.unit !== "days") {
    const gap = preset.n * (preset.unit === "hours" ? 3_600_000 : 60_000);
    const steps = Math.floor((from.getTime() - anchor.getTime()) / gap) + 1;
    return new Date(anchor.getTime() + steps * gap);
  }
  return nextDayIntervalDate(preset.n, anchor, from, timezone);
}

/** A stale dispatch time is not proof that the worker is offline or the previous run failed. */
export function routineScheduleDelayed(
  routine: { active: boolean; nextRunAt: number | null },
  now = Date.now(),
): boolean {
  // Allow normal dispatch latency and a short deployment/startup gap.
  const graceMs = 5 * 60_000;
  return (
    routine.active &&
    routine.nextRunAt !== null &&
    Number.isFinite(routine.nextRunAt) &&
    Number.isFinite(now) &&
    now - routine.nextRunAt > graceMs
  );
}

// ---------------------------------------------------------------------------
// JARVIS dispatch seam: {space_id, method, params} -> outcome object.
// space_id is the signed envelope Space; a payload routine_space_id that
// disagrees is a cross-Space refusal, never a silent re-scope.
// ---------------------------------------------------------------------------

export class RoutinesScheduleError extends Error {
  reason: string;
  constructor(reason: string, message: string) {
    super(message);
    this.name = "RoutinesScheduleError";
    this.reason = reason;
  }
}

export interface RoutinesScheduleRequest {
  space_id: string;
  method: string;
  params?: Record<string, unknown>;
}

function requireString(params: Record<string, unknown>, key: string): string {
  const value = params[key];
  if (typeof value !== "string") {
    throw new RoutinesScheduleError("bad_params", `${key} must be a string`);
  }
  return value;
}

function requireNumber(params: Record<string, unknown>, key: string): number {
  const value = params[key];
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw new RoutinesScheduleError("bad_params", `${key} must be a finite number`);
  }
  return value;
}

function presetInput(params: Record<string, unknown>): CronPresetInput {
  const raw = params.preset;
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    throw new RoutinesScheduleError("bad_params", "preset must be an object");
  }
  const preset = raw as Record<string, unknown>;
  if (!CRON_FREQS.includes(preset.freq as CronFreq)) {
    throw new RoutinesScheduleError("bad_params", `unknown preset freq: ${String(preset.freq)}`);
  }
  const unit = preset.unit;
  if (unit !== undefined && unit !== "minutes" && unit !== "hours" && unit !== "days") {
    throw new RoutinesScheduleError("bad_params", `unknown preset unit: ${String(unit)}`);
  }
  return {
    freq: preset.freq as CronFreq,
    n: typeof preset.n === "number" ? preset.n : undefined,
    unit: unit as CronUnit | undefined,
    time: typeof preset.time === "string" ? preset.time : undefined,
    cron: typeof preset.cron === "string" ? preset.cron : undefined,
  };
}


// ---------------------------------------------------------------------------
// Dispatch judgement (dual-engine fourth batch; see header deviation note)
// ---------------------------------------------------------------------------

export type MissedRunDecision = "due" | "catch_up_once" | "skip";

/** Missed-run rule: not missed = due; missed within 1.5 intervals =
 * catch up once; older = skip (never pile up catch-ups). An unknown
 * interval catches up once rather than dropping the run. */
export function missedRunDecision(
  nextRunMs: number | null,
  nowMs: number,
  intervalMs: number | null,
): MissedRunDecision {
  if (nextRunMs === null || !Number.isFinite(nextRunMs)) return "due";
  const missed = nowMs - nextRunMs;
  if (missed <= 0) return "due";
  if (intervalMs === null || !Number.isFinite(intervalMs) || intervalMs <= 0) {
    return "catch_up_once";
  }
  return missed <= intervalMs * 1.5 ? "catch_up_once" : "skip";
}

function windowMinutes(value: string): number | null {
  const parts = value.trim().split(":");
  if (parts.length !== 2) return null;
  const hour = Number(parts[0]);
  const minute = Number(parts[1]);
  if (!Number.isInteger(hour) || !Number.isInteger(minute)) return null;
  if (hour < 0 || hour > 23 || minute < 0 || minute > 59) return null;
  return hour * 60 + minute;
}

function localParts(
  momentMs: number,
  zone: string,
): { hour: number; minute: number; weekday: string } | null {
  try {
    const parts: Record<string, string> = {};
    const formatter = new Intl.DateTimeFormat("en-US", {
      timeZone: zone,
      hourCycle: "h23",
      hour: "2-digit",
      minute: "2-digit",
      weekday: "short",
    });
    for (const part of formatter.formatToParts(new Date(momentMs))) {
      if (part.type !== "literal") parts[part.type] = part.value;
    }
    return {
      hour: Number(parts.hour ?? 0) % 24,
      minute: Number(parts.minute ?? 0),
      weekday: parts.weekday ?? "",
    };
  } catch {
    return null;
  }
}

export interface ExecutionWindowVerdict {
  inWindow: boolean;
  /** "ok" | "all_day" | "invalid_timezone" | "invalid_window" */
  reason: string;
}

/** [start, end) in the routine's own zone; equal = all day;
 * start > end crosses midnight. Bad zone/window data is treated as
 * in-window (one bad row must not stop a routine forever) with the
 * reason surfaced so the caller can log it. */
export function executionWindowVerdict(
  windowStart: string,
  windowEnd: string,
  timezone: string,
  momentMs: number,
): ExecutionWindowVerdict {
  const zone = timezone.trim() || "Asia/Shanghai";
  const local = localParts(momentMs, zone);
  if (!local) return { inWindow: true, reason: "invalid_timezone" };
  const startM = windowMinutes(windowStart.trim() || "08:00");
  const endM = windowMinutes(windowEnd.trim() || "22:00");
  if (startM === null || endM === null) {
    return { inWindow: true, reason: "invalid_window" };
  }
  if (startM === endM) return { inWindow: true, reason: "all_day" };
  const nowM = local.hour * 60 + local.minute;
  const inWindow =
    startM < endM
      ? nowM >= startM && nowM < endM
      : nowM >= startM || nowM < endM;
  return { inWindow, reason: "ok" };
}

/** Weekday/weekend condition in the routine's zone; empty allows,
 * a bad zone falls back to UTC. */
export function conditionAllows(
  condition: string,
  timezone: string,
  momentMs: number,
): boolean {
  const cond = condition.trim().toLowerCase();
  if (!cond) return true;
  const zone = timezone.trim() || "Asia/Shanghai";
  const local = localParts(momentMs, zone) ?? localParts(momentMs, "UTC");
  const weekend = local?.weekday === "Sat" || local?.weekday === "Sun";
  return cond === "weekday" ? !weekend : weekend;
}

export function dispatchRoutinesSchedule(
  request: RoutinesScheduleRequest,
): Record<string, unknown> {
  const spaceId = typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!spaceId) {
    throw new RoutinesScheduleError("space_missing", "space_id is required");
  }
  const params = request.params ?? {};
  const routineSpace = params.routine_space_id;
  if (routineSpace !== undefined && routineSpace !== null && routineSpace !== spaceId) {
    throw new RoutinesScheduleError(
      "cross_space",
      "routine belongs to another Space; schedule judgement refused",
    );
  }
  switch (request.method) {
    case "cron_from_preset":
      return { cron: cronFromPreset(presetInput(params)) };
    case "preset_from_cron":
      return { preset: presetFromCron(requireString(params, "cron")) };
    case "format_cron":
      return { text: formatCron(requireString(params, "cron")) };
    case "describe_preset": {
      const preset = { ...defaultCronPreset(), ...presetInput(params) } as CronPreset;
      const { lead, detail } = describeCronPreset(preset);
      return { lead, detail, text: formatSchedule(preset) };
    }
    case "classify_schedule": {
      const crons = params.crons;
      if (!Array.isArray(crons) || !crons.every((c) => typeof c === "string")) {
        throw new RoutinesScheduleError("bad_params", "crons must be a string array");
      }
      const list = crons as string[];
      return {
        one_shot: isOneShotRoutineCrons(list),
        mixed_one_shot: hasMixedOneShotSchedule(list),
        uneven: list.length === 1 ? (unevenInterval(list[0] as string) ?? null) : null,
      };
    }
    case "interval_amounts": {
      const unit = requireString(params, "unit") as CronUnit;
      if (unit !== "minutes" && unit !== "hours" && unit !== "days") {
        throw new RoutinesScheduleError("bad_params", `unknown unit: ${unit}`);
      }
      const current = typeof params.current === "number" ? params.current : undefined;
      return { amounts: cronIntervalAmounts(unit, current), max: CRON_INTERVAL_MAX[unit] };
    }
    case "clamp_interval": {
      const unit = requireString(params, "unit") as CronUnit;
      if (unit !== "minutes" && unit !== "hours" && unit !== "days") {
        throw new RoutinesScheduleError("bad_params", `unknown unit: ${unit}`);
      }
      return { n: clampIntervalAmount(requireNumber(params, "n"), unit) };
    }
    case "next_day_interval": {
      const next = nextDayIntervalDate(
        requireNumber(params, "days"),
        new Date(requireNumber(params, "anchor_ms")),
        new Date(requireNumber(params, "from_ms")),
        typeof params.timezone === "string" ? params.timezone : "UTC",
      );
      return { next_ms: next.getTime() };
    }
    case "next_uneven_run": {
      const cron = requireString(params, "cron");
      const next = nextUnevenRoutineRunDate(
        cron,
        new Date(requireNumber(params, "anchor_ms")),
        new Date(requireNumber(params, "now_ms")),
        typeof params.timezone === "string" ? params.timezone : "UTC",
      );
      return { next_ms: next ? next.getTime() : null, uneven: next !== null };
    }
    case "schedule_delayed": {
      const nextRun = params.next_run_ms;
      return {
        delayed: routineScheduleDelayed(
          {
            active: params.active === true,
            nextRunAt: typeof nextRun === "number" ? nextRun : null,
          },
          typeof params.now_ms === "number" ? params.now_ms : Date.now(),
        ),
      };
    }
    case "missed_run": {
      const nextRun = params.next_run_ms;
      const interval = params.interval_ms;
      return {
        decision: missedRunDecision(
          typeof nextRun === "number" ? nextRun : null,
          requireNumber(params, "now_ms"),
          typeof interval === "number" ? interval : null,
        ),
      };
    }
    case "execution_window": {
      const verdict = executionWindowVerdict(
        typeof params.window_start === "string" ? params.window_start : "",
        typeof params.window_end === "string" ? params.window_end : "",
        typeof params.timezone === "string" ? params.timezone : "",
        requireNumber(params, "moment_ms"),
      );
      return { in_window: verdict.inWindow, reason: verdict.reason };
    }
    case "condition_allows": {
      return {
        allowed: conditionAllows(
          typeof params.condition === "string" ? params.condition : "",
          typeof params.timezone === "string" ? params.timezone : "",
          requireNumber(params, "moment_ms"),
        ),
      };
    }
    case "localized_clock":
      return {
        text: localizedClock(
          requireString(params, "time"),
          typeof params.locale === "string" ? params.locale : "en",
        ),
      };
    default:
      throw new RoutinesScheduleError(
        "method_unknown",
        `unknown routines schedule method: ${String(request.method)}`,
      );
  }
}

// One-shot JSON entry: `echo '<request>' | node sidecar/src/routines-schedule.ts`
// prints { ok: true, result } or { ok: false, error: { name, message, reason } }.
// The persistent sidecar host imports dispatchRoutinesSchedule instead.
const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(readFileSync(0, "utf8")) as RoutinesScheduleRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchRoutinesSchedule(request) }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
