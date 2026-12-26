// Natural-language schedule core: Chinese/English routine time
// phrases ("每天早上 8 点", "every Monday at 9am", "周末 10 点")
// judged into a 5-field cron + description, or refused with the
// registered hint. Deterministic grammar only; unrecognised text
// is never guessed into a cron.
//
// Upstream provenance: schedule judgement form after Rakazo
// (Apache-2.0, commit 1cf4ae3349e602973d8212eb30edb941a26698b3)
// packages/core/src/routines/schedule.ts; preset -> cron
// construction is NOT reimplemented here, it reuses
// cronFromPreset from ./routines-schedule.ts (the same Rakazo
// port), so cron construction keeps one authority. Directory-
// level licence: packages/core/package.json declares
// "license": "Apache-2.0", covered by the repository root
// LICENSE and NOTICE; no enterprise/ee/AGPL/BSL/SSPL code
// exists in these paths. See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from
// the deleted Python judgement in src/tasks/natural_schedule.py):
// - The bilingual grammar (period words 早上/下午/凌晨, weekday
//   lists 一三五 / mon,wed,fri, monthly day, weekend, hourly
//   minute), the field-cron shapes presets cannot express
//   (weekend 0,6 / monthly non-1st / weekday lists / hourly
//   minute), descriptions and refusal hints are JARVIS's own
//   judgement, moved here verbatim so natural-language -> cron
//   has ONE authority; the Python _fields_cron bypass that
//   constructed cron outside the TS core is deleted.
// - A raw 5-field cron passes through normalised; calendar
//   validity stays with the caller's CronSchedule check.
// - Space guard layer + JSON dispatch are the JARVIS seam
//   (Space added last per Hughes ruling): the signed envelope
//   Space must match the params Space (enforced in server.ts),
//   a payload claiming a Space must claim the envelope Space,
//   and an explicitly unbound call travels under the
//   global_legacy bucket (routines precedent). Routine create
//   passes its validated space_id, update passes the routine's
//   current space_id.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { cronFromPreset } from "./routines-schedule.ts";

export const GLOBAL_SPACE = "global_legacy";

export class NaturalScheduleError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "NaturalScheduleError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new NaturalScheduleError(reason, message);
}

const CN_WEEKDAYS: Record<string, number> = {
  "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "日": 0, "天": 0,
  "1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 0, "0": 0,
};

const EN_WEEKDAYS: Record<string, number> = {
  mon: 1, monday: 1, tue: 2, tues: 2, tuesday: 2,
  wed: 3, wednesday: 3, thu: 4, thur: 4, thurs: 4, thursday: 4,
  fri: 5, friday: 5, sat: 6, saturday: 6,
  sun: 0, sunday: 0,
};

const PERIODS = [
  "早上", "上午", "中午", "下午", "晚上", "傍晚", "凌晨", "半夜", "夜里", "夜间",
];

const HINT =
  "时间看不懂，请这样写：每天早上 8 点 / 每周一三五 9:30 / " +
  "工作日 8:30 / 每月 1 号 9 点 / 每小时 / 每 15 分钟";

type Clock = [number, number];

function parseHhmm(text: string): Clock | null {
  let s = text.trim().toLowerCase();
  let ampm: string | null = null;
  if (s.endsWith("am")) {
    ampm = "am";
    s = s.slice(0, -2).trim();
  } else if (s.endsWith("pm")) {
    ampm = "pm";
    s = s.slice(0, -2).trim();
  }
  let hour: number;
  let minute: number;
  let match = /^(\d{1,2})[:：](\d{1,2})$/.exec(s);
  if (match) {
    hour = Number(match[1]);
    minute = Number(match[2]);
  } else if ((match = /^(\d{1,2})\s*点\s*半$/.exec(s))) {
    hour = Number(match[1]);
    minute = 30;
  } else if ((match = /^(\d{1,2})\s*点?$/.exec(s))) {
    hour = Number(match[1]);
    minute = 0;
  } else {
    return null;
  }
  if (hour > 23 || minute > 59) return null;
  if (ampm === "am" && hour === 12) hour = 0;
  else if (ampm === "pm" && hour < 12) hour += 12;
  return [hour, minute];
}

function splitTimeTail(text: string): [string, Clock | null] {
  const s = text.trim();
  let match =
    /(\d{1,2}[:：]\d{1,2}\s*(?:am|pm)?|\d{1,2}\s*点\s*半|\d{1,2}\s*点)\s*$/i
      .exec(s);
  if (match) {
    const parsed = parseHhmm(match[1] as string);
    if (parsed !== null) return [s.slice(0, match.index).trim(), parsed];
  }
  match = /(\d{1,2}[:：]\d{1,2}\s*(?:am|pm)?|\d{1,2}\s*(?:am|pm))\s*$/i.exec(s);
  if (match) {
    const parsed = parseHhmm(match[1] as string);
    if (parsed !== null) return [s.slice(0, match.index).trim(), parsed];
  }
  return [s, null];
}

function cnPeriodHour(period: string, hour: number): number {
  if (["下午", "晚上", "傍晚", "夜里", "夜间"].includes(period)) {
    return hour < 12 ? hour + 12 : hour;
  }
  if (period === "凌晨" || period === "半夜") {
    return hour < 12 ? hour : hour % 12;
  }
  return hour;
}

function stripPeriod(head: string): [string, string | null] {
  const s = head.trim();
  for (const period of PERIODS) {
    if (s.endsWith(period)) {
      return [s.slice(0, -period.length).trim(), period];
    }
  }
  return [s, null];
}

function cnWeekdayList(text: string): number[] | null {
  let s = text.trim().replace(/^(每)?周|^(每)?星期|^(每)?礼拜/, "");
  s = s.replaceAll("、", ",").replaceAll("，", ",")
    .replaceAll("和", ",").replaceAll(" ", ",");
  const days: number[] = [];
  for (const rawPart of s.split(",")) {
    const part = rawPart.trim();
    if (!part) continue;
    if (part in CN_WEEKDAYS) {
      days.push(CN_WEEKDAYS[part] as number);
    } else if (
      part.length > 1 && [...part].every((ch) => ch in CN_WEEKDAYS)
    ) {
      for (const ch of part) days.push(CN_WEEKDAYS[ch] as number);
    } else {
      return null;
    }
  }
  return days.length ? [...new Set(days)].sort((a, b) => a - b) : null;
}

function enWeekdayList(text: string): number[] | null {
  const s = text.trim().toLowerCase().replaceAll(",", " ")
    .replaceAll(" and ", " ");
  const days: number[] = [];
  for (const part of s.split(/\s+/).filter(Boolean)) {
    if (part in EN_WEEKDAYS) days.push(EN_WEEKDAYS[part] as number);
    else return null;
  }
  return days.length ? [...new Set(days)].sort((a, b) => a - b) : null;
}

function clockText(hour: number, minute: number): string {
  const period = hour >= 12 ? "PM" : "AM";
  const hour12 = hour % 12 || 12;
  return `${hour12}:${String(minute).padStart(2, "0")} ${period}`;
}

function fieldsCron(
  minute: number,
  hour: number | string,
  dom = "*",
  dow = "*",
): string {
  return `${minute} ${hour} ${dom} * ${dow}`;
}

function pad2(n: number): string {
  return String(n).padStart(2, "0");
}

export interface NaturalScheduleResult {
  cron: string;
  description: string;
}

export function parseNaturalSchedule(text: unknown): NaturalScheduleResult {
  const raw = typeof text === "string" ? text.trim() : "";
  if (!raw) fail("bad_schedule_text", HINT);
  // Already a 5-field cron: pass through (caller re-validates).
  if (
    /^[0-9*,/\-a-zA-Z]+\s+[0-9*,/\-a-zA-Z]+\s+[0-9*,/\-a-zA-Z]+\s+[0-9*,/\-a-zA-Z]+\s+[0-9*,/\-a-zA-Z]+$/
      .test(raw)
  ) {
    return {
      cron: raw.split(/\s+/).join(" "),
      description: `按 cron ${raw} 执行`,
    };
  }
  const low = raw.toLowerCase();

  // 每分钟 / every minute
  if (
    ["每分钟", "每分", "每一分钟"].includes(raw) ||
    ["every minute", "each minute"].includes(low)
  ) {
    return {
      cron: cronFromPreset({ freq: "Interval", n: 1, unit: "minutes" }),
      description: "每分钟执行一次",
    };
  }
  let match = /^每\s*(\d{1,2})\s*分钟$/.exec(raw) ??
    /^every\s+(\d{1,2})\s+minutes?$/.exec(low);
  if (match) {
    const step = Number(match[1]);
    if (step >= 1 && step <= 59) {
      return {
        cron: cronFromPreset({ freq: "Interval", n: step, unit: "minutes" }),
        description: `每 ${step} 分钟执行一次`,
      };
    }
    fail("bad_schedule_text", HINT);
  }
  // 每小时 / every hour
  if (["每小时", "每小時"].includes(raw) || ["every hour", "hourly"].includes(low)) {
    return {
      cron: cronFromPreset({ freq: "Every hour" }),
      description: "每小时执行一次",
    };
  }
  match = /^每小时\s*(\d{1,2})\s*分$/.exec(raw);
  if (match && Number(match[1]) <= 59) {
    const minute = Number(match[1]);
    return {
      cron: fieldsCron(minute, "*"),
      description: `每小时第 ${minute} 分执行`,
    };
  }

  const [tailHead, tailAt] = splitTimeTail(raw);
  const [periodHead, period] = stripPeriod(tailHead);
  let at = tailAt;
  if (period !== null && at !== null) {
    at = [cnPeriodHour(period, at[0]), at[1]];
    if (at[0] > 23) fail("bad_schedule_text", HINT);
  }
  // English trailing "at" ("every day at 9am" -> head "every day at").
  const head = periodHead.replace(/\s+at\s*$/i, "").trim();
  const headLow = head.toLowerCase();

  // 工作日 / 周末
  if (
    ["工作日", "每个工作日", "每周工作日"].includes(head) ||
    ["weekday", "weekdays", "every weekday", "every weekdays"].includes(headLow)
  ) {
    if (at === null) {
      fail("bad_schedule_text", "工作日几点？例如：工作日 8:30");
    }
    const clock = at as Clock;
    return {
      cron: cronFromPreset({ freq: "Weekdays", time: clockText(clock[0], clock[1]) }),
      description: `每个工作日 ${pad2(clock[0])}:${pad2(clock[1])} 执行`,
    };
  }
  if (
    ["周末", "每个周末", "每周末"].includes(head) ||
    ["weekend", "weekends", "every weekend"].includes(headLow)
  ) {
    if (at === null) {
      fail("bad_schedule_text", "周末几点？例如：周末 10 点");
    }
    const clock = at as Clock;
    return {
      cron: fieldsCron(clock[1], clock[0], "*", "0,6"),
      description: `每个周末 ${pad2(clock[0])}:${pad2(clock[1])} 执行`,
    };
  }

  // 每月 X 号
  match = /^每月\s*(\d{1,2})\s*号$/.exec(head) ??
    /^(?:monthly on the|every month on day)\s+(\d{1,2})(?:st|nd|rd|th)?$/
      .exec(headLow);
  if (match) {
    const day = Number(match[1]);
    if (day < 1 || day > 31) fail("bad_schedule_text", HINT);
    if (at === null) {
      fail("bad_schedule_text", "每月几号几点？例如：每月 1 号 9 点");
    }
    const clock = at as Clock;
    if (day === 1) {
      return {
        cron: cronFromPreset({
          freq: "Every month",
          time: clockText(clock[0], clock[1]),
        }),
        description: `每月 ${day} 号 ${pad2(clock[0])}:${pad2(clock[1])} 执行`,
      };
    }
    return {
      cron: fieldsCron(clock[1], clock[0], String(day)),
      description: `每月 ${day} 号 ${pad2(clock[0])}:${pad2(clock[1])} 执行`,
    };
  }

  // 每周 X（中文 / 英文）
  let days: number[] | null = null;
  if (/^(每)?(周|星期|礼拜)/.test(head)) {
    days = cnWeekdayList(head);
  } else if (
    headLow.startsWith("every ") &&
    ["mon", "tue", "wed", "thu", "fri", "sat", "sun"].some(
      (word) => headLow.includes(word),
    )
  ) {
    days = enWeekdayList(headLow.slice("every ".length));
  }
  if (days !== null) {
    if (at === null) {
      fail("bad_schedule_text", "周几几点？例如：每周一三五 9:30");
    }
    const clock = at as Clock;
    const dow = days.join(",");
    const names = days.map((d) => "日一二三四五六"[d]).join("、");
    if (days.length === 1 && days[0] === 1) {
      return {
        cron: cronFromPreset({
          freq: "Every week",
          time: clockText(clock[0], clock[1]),
        }),
        description: `每周${names} ${pad2(clock[0])}:${pad2(clock[1])} 执行`,
      };
    }
    return {
      cron: fieldsCron(clock[1], clock[0], "*", dow),
      description: `每周${names} ${pad2(clock[0])}:${pad2(clock[1])} 执行`,
    };
  }

  // 每天 / every day / daily
  if (
    ["每天", "每日", "天天"].includes(head) ||
    ["every day", "daily", "everyday"].includes(headLow)
  ) {
    if (at === null) {
      fail("bad_schedule_text", "每天几点？例如：每天早上 8 点");
    }
    const clock = at as Clock;
    return {
      cron: cronFromPreset({
        freq: "Every day",
        time: clockText(clock[0], clock[1]),
      }),
      description: `每天 ${pad2(clock[0])}:${pad2(clock[1])} 执行`,
    };
  }

  // Bare period + time ("早上 8 点") or bare time ("8 点"/"9:30") -> daily.
  if (head === "" && at !== null) {
    const periodText = period ? `${period} ` : "";
    return {
      cron: cronFromPreset({
        freq: "Every day",
        time: clockText(at[0], at[1]),
      }),
      description: `每天${periodText}${pad2(at[0])}:${pad2(at[1])} 执行`,
    };
  }
  const parsed = parseHhmm(raw);
  if (parsed !== null) {
    return {
      cron: cronFromPreset({
        freq: "Every day",
        time: clockText(parsed[0], parsed[1]),
      }),
      description: `每天 ${pad2(parsed[0])}:${pad2(parsed[1])} 执行`,
    };
  }

  return fail("bad_schedule_text", HINT);
}

// ---------------------------------------------------------------------------
// JSON dispatch (Space guard layer)
// ---------------------------------------------------------------------------

export interface NaturalScheduleRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return; // unbound: envelope bucket carries the call
  if (space !== envelopeSpace) {
    fail("space_mismatch",
      "payload space does not match the signed envelope space");
  }
}

export function dispatchNaturalSchedule(
  request: NaturalScheduleRequest,
): Record<string, unknown> {
  const envelopeSpace = typeof request.space_id === "string"
    ? request.space_id.trim()
    : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = request.params ?? {};
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.routine_space_id);
  switch (request.method) {
    case "parse_natural_schedule": {
      if (typeof params.text !== "string") {
        fail("bad_params", "text must be a string");
      }
      const result = parseNaturalSchedule(params.text);
      return { cron: result.cron, description: result.description };
    }
    default:
      return fail("unknown_method",
        `unknown natural schedule method: ${String(request.method)}`);
  }
}

// One-shot test transport: request JSON on stdin, envelope JSON on
// stdout. The persistent sidecar host imports the dispatch instead.
const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as NaturalScheduleRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchNaturalSchedule(request) }),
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
