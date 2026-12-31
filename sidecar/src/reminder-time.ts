// Reminder natural-language time core: Chinese reminder phrases
// ("明天下午三点提醒我开会", "每天十点", "3天后", "提前10分钟…")
// judged into an absolute run instant + repeat rule + title, or
// refused with the registered clarification question. Deterministic
// grammar only; an ambiguous time is asked back, never guessed.
//
// Upstream provenance: schedule judgement form after Rakazo
// (Apache-2.0, commit 1cf4ae3349e602973d8212eb30edb941a26698b3)
// packages/core/src/routines/schedule.ts; wall-clock conversion is
// NOT reimplemented here, it reuses wallTime/instantOfWallTime from
// ./routines-schedule.ts (the same Rakazo port), so wall-clock
// judgement keeps one authority. Directory-level licence: root
// package.json declares "license": "Apache-2.0", covered by the
// repository root LICENSE and NOTICE; no enterprise/ee/AGPL/BSL/
// SSPL code exists in these paths. See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python judgement in src/tasks/reminder_time.py):
// - The Chinese grammar (relative delay, daily/weekly repeat,
//   absolute and month-day dates, relative day, weekday prefixes,
//   period words, Chinese numerals, lead-time phrase, title
//   extraction) and every clarification question are JARVIS's own
//   judgement, moved here verbatim so reminder time judgement has
//   ONE authority alongside routines.natural; the Python copy is
//   deleted. local_timezone() environment resolution stays Python
//   (shape/seam): the adapter passes an IANA zone name or a fixed
//   offset, never a judgement.
// - DST gap deviation: a wall time inside a spring-forward gap
//   resolves to the end of the gap (instantOfWallTime, routines
//   precedent) where Python ZoneInfo fold=0 resolved it with the
//   pre-transition offset (up to the gap length later). Ambiguous
//   fall-back times resolve to the first occurrence in both.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts), a payload
//   claiming a Space must claim the envelope Space, and an
//   explicitly unbound call travels under the global_legacy bucket
//   (routines precedent). Reminder create passes its validated
//   space_id, update passes the reminder's current space_id; the
//   bucket grants nothing.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { instantOfWallTime, validTimezoneOrUtc, wallTime } from "./routines-schedule.ts";

export const GLOBAL_SPACE = "global_legacy";

export class ReminderTimeError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "ReminderTimeError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new ReminderTimeError(reason, message);
}

function clarify(question: string): never {
  return fail("needs_clarification", question);
}

export type ZoneSpec =
  | { kind: "iana"; name: string }
  | { kind: "offset"; offset_minutes: number };

export interface ReminderSpec {
  title: string;
  run_at_epoch_us: number;
  repeat_kind: string; // once / daily / weekly
  weekday: number | null; // 0=Monday
  hour: number | null;
  minute: number | null;
  time_text: string;
  source_text: string;
  lead_minutes: number;
}

const WEEKDAY_NAMES = "一二三四五六日";
const WEEKDAY_INDEX: Record<string, number> = {
  "一": 0, "二": 1, "三": 2, "四": 3, "五": 4, "六": 5, "日": 6, "天": 6,
};

const CN_DIGITS: Record<string, number> = {
  "零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3,
  "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
};

const PERIOD_WORDS = [
  "凌晨", "清晨", "早上", "早晨", "上午", "中午", "午后",
  "下午", "傍晚", "晚上", "晚间", "夜里", "夜间",
];

const DELAY_RE =
  /(?<num>(?:\d+(?:\.\d+)?)|[零〇一二两三四五六七八九十百]+|半)\s*个?\s*(?<unit>秒钟|秒|分钟|分|小时|钟头|天|日|周|星期)\s*(?:之|以)?后/;

const UNIT_SECONDS: Record<string, number> = {
  "秒": 1.0, "秒钟": 1.0, "分": 60.0, "分钟": 60.0,
  "小时": 3600.0, "钟头": 3600.0, "天": 86400.0, "日": 86400.0,
  "周": 604800.0, "星期": 604800.0,
};

const REL_DAY_RE = /(?<day>大后天|后天|明天|明日|今天|今日)/;
const REL_OFFSET: Record<string, number> = {
  "今天": 0, "今日": 0, "明天": 1, "明日": 1, "后天": 2, "大后天": 3,
};

const REPEAT_DAILY_RE = /(?<every>每天|每日|天天)/;
const REPEAT_WEEKLY_RE = /每\s*(?:个\s*)?(?:周|星期|礼拜)\s*(?<wd>[一二三四五六日天])/;
const WEEKDAY_RE =
  /(?<prefix>下下|下|本|这)?\s*(?:周|星期|礼拜)\s*(?<wd>[一二三四五六日天])/;
const VAGUE_RE = /晚点|晚些|稍后|待会|待会儿|过会|过会儿|有空|改天|回头|改日|等会|等会儿/;
const DATE_HINT_RE =
  /今天|今日|明天|明日|后天|大后天|下周|下个?星期|这周|本周|周[一二三四五六日天]|星期[一二三四五六日天]|礼拜[一二三四五六日天]|\d{1,4}\s*[年月日号]|[一二三四五六七八九十]{1,3}\s*月/;

// 「2026-12-25」「2026/12/25」「2026.12.25」「2026年12月25日」。
const ABS_DATE_RE =
  /(?<year>\d{4})\s*[-/.年]\s*(?<month>\d{1,2})\s*[-/.月]\s*(?<day>\d{1,2})\s*[日号]?/;
// 「12月25日」「12月25号」：缺年份，按今年/明年判定；已过则反问。
const CN_MONTH_DAY_RE =
  /(?<month>\d{1,2}|[一二三四五六七八九十]{1,3})\s*月\s*(?<day>\d{1,2}|[一二三四五六七八九十]{1,3})\s*[日号]/;
// 「每月5号」：识别出来但明确拒绝，避免静默落成 today/tomorrow。
const MONTHLY_RE = /每\s*(?:个\s*)?月\s*(?<day>\d{1,2}|[一二三四五六七八九十]{1,3})\s*[日号]/;
// 看起来像日期、但本解析器不认识的形态：必须反问，不许猜。
const DATE_LIKE_RE =
  /(?:下下|下|上|本|这个|下个|上个)\s*月|\d{1,2}\s*月|月\s*(?:底|初|中)|\d{1,2}\s*[日号]|\d{4}\s*[-/.年]/;

const COLON_RE = /(?<hour>\d{1,2})\s*[:：]\s*(?<minute>\d{1,2})/;
const CLOCK_RE = new RegExp(
  `(?<period>${PERIOD_WORDS.join("|")})?\\s*` +
    "(?<hour>\\d{1,2}|[零〇一二两三四五六七八九十]{1,3})\\s*(?:点|时)" +
    "(?<minute>半|一刻|三刻|(?:\\d{1,2}|[零〇一二三四五六七八九十]{1,3})分)?",
);

const FILLER_RE =
  /(?:提醒我一下|提醒一下我|提醒我|提醒一下|提醒下我|提醒|叫我一声|叫我|记得|别忘了|别忘记|麻烦|帮我|请你|请)/g;
const EDGE_RE =
  /^[\s,，。、;；:：!！?？~～.。的]+|[\s,，。、;；:：!！?？~～.。的]+$/g;

// 提前量短语：「提前10分钟」「提前半小时」「提前 2 小时」「提前一天」。
// 只认紧贴「提前」的量词短语；上限 7 天，超出按没说处理（不猜）。
const LEAD_RE =
  /提前\s*(?:(半)\s*)?(?:(\d+|[零一二三四五六七八九十百]+)\s*)?(分钟|分|小时|个小时|天)/;
const LEAD_MAX_MINUTES = 7 * 24 * 60;

type Span = [number, number];

interface Match {
  text: string;
  span: Span;
  groups: Record<string, string | undefined>;
}

function search(re: RegExp, text: string, from = 0): Match | null {
  const m = re.exec(text.slice(from));
  if (!m) return null;
  const start = from + m.index;
  return {
    text: m[0],
    span: [start, start + m[0].length],
    groups: (m.groups ?? {}) as Record<string, string | undefined>,
  };
}

function cnDigit(ch: string): number {
  const value = CN_DIGITS[ch];
  if (value === undefined) fail("invalid_number", ch);
  return value as number;
}

function cnInt(token: string): number {
  const t = token.trim();
  if (!t) fail("invalid_number", "empty number");
  if (/^\d+$/.test(t)) return Number(t);
  if (t.includes("百")) {
    const at = t.indexOf("百");
    const left = t.slice(0, at);
    const right = t.slice(at + 1);
    const hundreds = left ? cnDigit(left) : 1;
    return hundreds * 100 + (right ? cnInt(right) : 0);
  }
  if (t.includes("十")) {
    const at = t.indexOf("十");
    const left = t.slice(0, at);
    const right = t.slice(at + 1);
    const tens = left ? cnDigit(left) : 1;
    const ones = right ? cnDigit(right) : 0;
    return tens * 10 + ones;
  }
  if (t.length === 1) return cnDigit(t);
  return Number([...t].map((ch) => String(cnDigit(ch))).join(""));
}

function extractLead(text: string): [number, string] {
  const m = LEAD_RE.exec(text || "");
  if (!m) return [0, ""];
  const half = m[1];
  const number = m[2];
  const unit = m[3] as string;
  if (half && number) return [0, ""]; // 「提前半2小时」类病句不猜
  let minutes: number;
  if (half) {
    minutes = ({ "分钟": 0, "分": 0, "小时": 30, "个小时": 30, "天": 720 } as Record<string, number>)[unit] as number;
  } else if (number) {
    let value: number;
    try {
      value = cnInt(number);
    } catch {
      return [0, ""]; // 数字读不出按没说
    }
    minutes = value *
      (({ "分钟": 1, "分": 1, "小时": 60, "个小时": 60, "天": 1440 } as Record<string, number>)[unit] as number);
  } else {
    return [0, ""];
  }
  if (minutes <= 0 || minutes > LEAD_MAX_MINUTES) return [0, ""];
  return [minutes, m[0]];
}

function numberValue(token: string): number {
  const t = token.trim();
  if (t === "半") return 0.5;
  const parsed = Number(t);
  if (t !== "" && Number.isFinite(parsed) && /^[\d.]+$/.test(t)) return parsed;
  return cnInt(t);
}

function delaySeconds(match: Match): number {
  const amount = numberValue(match.groups.num as string);
  const seconds = amount * (UNIT_SECONDS[match.groups.unit as string] as number);
  if (seconds <= 0) {
    clarify("提醒时间必须晚于现在，请重新说一个未来的时间。");
  }
  return seconds;
}

function applyPeriod(hour: number, period: string | null): number {
  if (period !== null &&
    ["下午", "午后", "傍晚", "晚上", "晚间", "夜里", "夜间"].includes(period)) {
    if (hour === 12 && ["晚上", "晚间", "夜里", "夜间"].includes(period)) return 0;
    return hour < 12 ? hour + 12 : hour;
  }
  if (period === "中午") return hour < 11 ? hour + 12 : hour;
  if (period === "凌晨") return hour === 12 ? 0 : hour;
  return hour;
}

function periodBefore(text: string, index: number): string | null {
  const prefix = text.slice(0, index).replace(/\s+$/, "");
  for (const word of [...PERIOD_WORDS].sort((a, b) => b.length - a.length)) {
    if (prefix.endsWith(word)) return word;
  }
  return null;
}

function parseMinute(token: string | undefined): number {
  if (!token) return 0;
  if (token === "半") return 30;
  if (token === "一刻") return 15;
  if (token === "三刻") return 45;
  return cnInt(token.replace(/分$/, ""));
}

function overlaps(span: Span, others: Span[]): boolean {
  return others.some(([s, e]) => span[0] < e && span[1] > s);
}

function validateClock(hour: number, minute: number, raw: string): void {
  if (!(hour >= 0 && hour <= 23 && minute >= 0 && minute <= 59)) {
    clarify(`「${raw}」不是有效时刻。请说一个具体时间，例如「明天上午九点」。`);
  }
}

interface Clock {
  hour: number;
  minute: number;
  span: Span;
  raw: string;
  period: string | null;
}

function extractClock(text: string, skipSpans: Span[] = []): Clock | null {
  // skip_spans 是日期/重复词区间，必须跳过，否则「周一九点」会被当成
  // 「一九点」（19 点）——实际踩过的坑，判定与 Python 原版逐字一致。
  let position = 0;
  for (;;) {
    const colon = search(COLON_RE, text, position);
    if (colon === null) break;
    if (overlaps(colon.span, skipSpans)) {
      position = colon.span[0] + 1;
      continue;
    }
    const rawHour = Number(colon.groups.hour);
    const minute = Number(colon.groups.minute);
    const period = periodBefore(text, colon.span[0]);
    let span = colon.span;
    let raw = colon.text;
    if (period) {
      let start = colon.span[0] - period.length;
      while (start > 0 && /\s/.test(text[start - 1] as string)) start -= 1;
      span = [start, colon.span[1]];
      raw = text.slice(span[0], span[1]);
    }
    const hour = applyPeriod(rawHour, period);
    validateClock(hour, minute, raw);
    return { hour, minute, span, raw, period };
  }

  position = 0;
  for (;;) {
    const match = search(CLOCK_RE, text, position);
    if (match === null) return null;
    if (overlaps(match.span, skipSpans)) {
      position = match.span[0] + 1;
      continue;
    }
    const period = match.groups.period ?? periodBefore(text, match.span[0]);
    const rawHour = cnInt(match.groups.hour as string);
    const minute = parseMinute(match.groups.minute);
    const hour = applyPeriod(rawHour, period);
    let span = match.span;
    if (period && !match.groups.period) {
      span = [Math.max(0, match.span[0] - period.length), match.span[1]];
    }
    const raw = text.slice(span[0], span[1]);
    validateClock(hour, minute, raw);
    return { hour, minute, span, raw, period };
  }
}

function weekdayName(index: number): string {
  return `周${WEEKDAY_NAMES[index]}`;
}

// Wall-clock helpers: a wall reading is the UTC timestamp showing the
// same fields (routines-schedule wallTime convention).
const DAY_MS = 86_400_000;

function wallFields(wall: number): {
  year: number; month: number; day: number; hour: number; minute: number; weekday: number;
} {
  const d = new Date(wall);
  return {
    year: d.getUTCFullYear(),
    month: d.getUTCMonth() + 1,
    day: d.getUTCDate(),
    hour: d.getUTCHours(),
    minute: d.getUTCMinutes(),
    weekday: (d.getUTCDay() + 6) % 7, // Monday=0, Python weekday()
  };
}

function wallOf(year: number, month: number, day: number, hour: number, minute: number): number {
  return Date.UTC(year, month - 1, day, hour, minute);
}

function validDate(year: number, month: number, day: number): boolean {
  if (month < 1 || month > 12 || day < 1 || day > 31) return false;
  const d = new Date(Date.UTC(year, month - 1, day));
  return d.getUTCFullYear() === year && d.getUTCMonth() === month - 1 &&
    d.getUTCDate() === day;
}

interface ZoneClock {
  wallNow: number;
  instantOfWall: (wall: number) => number;
}

function zoneClock(nowMs: number, zone: ZoneSpec): ZoneClock {
  if (zone.kind === "offset") {
    const offsetMs = zone.offset_minutes * 60_000;
    return { wallNow: nowMs + offsetMs, instantOfWall: (wall) => wall - offsetMs };
  }
  const name = validTimezoneOrUtc(zone.name);
  return {
    wallNow: wallTime(nowMs, name),
    instantOfWall: (wall) => instantOfWallTime(wall, name),
  };
}

function firstRunWall(
  wallNow: number,
  hour: number,
  minute: number,
  opts: {
    repeatKind: string;
    weekday?: number | null;
    relOffset?: number | null;
    weekPrefix?: string | null;
  },
): number {
  const local = wallFields(wallNow);
  const base = wallOf(local.year, local.month, local.day, 0, 0);
  const nowMinutes = local.hour * 60 + local.minute;
  const targetMinutes = hour * 60 + minute;
  const pad = (n: number) => String(n).padStart(2, "0");
  let day: number;

  if (opts.repeatKind === "daily") {
    day = targetMinutes > nowMinutes ? base : base + DAY_MS;
  } else if (opts.repeatKind === "weekly") {
    const weekday = opts.weekday as number;
    let days = (weekday - local.weekday + 7) % 7;
    if (days === 0 && targetMinutes <= nowMinutes) days = 7;
    day = base + days * DAY_MS;
  } else if (opts.relOffset !== null && opts.relOffset !== undefined) {
    day = base + opts.relOffset * DAY_MS;
    if (opts.relOffset === 0 && targetMinutes <= nowMinutes) {
      clarify(
        `今天 ${pad(hour)}:${pad(minute)} 已经过了，要改成明天吗？请说「明天」或一个新的时间。`,
      );
    }
  } else if (opts.weekday !== null && opts.weekday !== undefined) {
    const weekday = opts.weekday;
    let days = (weekday - local.weekday + 7) % 7;
    if (opts.weekPrefix === "下下") {
      days = days ? days + 7 : 14;
    } else if (opts.weekPrefix === "下") {
      days = days ? days : 7;
    } else if (opts.weekPrefix === "本" || opts.weekPrefix === "这") {
      if (days === 0 && targetMinutes <= nowMinutes) {
        clarify(
          `本周${weekdayName(weekday)} ${pad(hour)}:${pad(minute)} 已经过了，要改成下周吗？`,
        );
      }
    } else if (days === 0 && targetMinutes <= nowMinutes) {
      days = 7;
    }
    day = base + days * DAY_MS;
  } else {
    day = targetMinutes > nowMinutes ? base : base + DAY_MS;
  }
  const f = wallFields(day);
  return wallOf(f.year, f.month, f.day, hour, minute);
}

function resolveAbsDate(match: Match, raw: string): [number, number, number] {
  try {
    const year = Number(match.groups.year);
    const month = cnInt(match.groups.month as string);
    const day = cnInt(match.groups.day as string);
    if (!validDate(year, month, day)) throw new Error("invalid date");
    return [year, month, day];
  } catch (error) {
    if (error instanceof ReminderTimeError && error.reason === "needs_clarification") throw error;
    return clarify(`「${raw}」不是有效日期，请检查年月日（例如「2026-12-25」）。`);
  }
}

function resolveMonthDay(
  match: Match,
  wallNow: number,
  raw: string,
): [number, number, number] {
  const local = wallFields(wallNow);
  let month: number;
  let day: number;
  try {
    month = cnInt(match.groups.month as string);
    day = cnInt(match.groups.day as string);
    if (!validDate(local.year, month, day)) throw new Error("invalid date");
  } catch (error) {
    if (error instanceof ReminderTimeError && error.reason === "needs_clarification") throw error;
    return clarify(`「${raw}」不是有效日期，请检查月份和日期（例如「12月25日」）。`);
  }
  if (wallOf(local.year, month, day, 0, 0) <
    wallOf(local.year, local.month, local.day, 0, 0)) {
    clarify(
      `「${raw}」在今年（${local.year}）已经过去了。是明年吗？` +
        `请补充年份，例如「${local.year + 1}年${month}月${day}日」。`,
    );
  }
  return [local.year, month, day];
}

function extractTitle(original: string, spans: Span[]): string {
  const masked = [...original];
  for (const [start, end] of spans) {
    for (let i = Math.max(0, start); i < Math.min(masked.length, end); i += 1) {
      masked[i] = "";
    }
  }
  let remaining = masked.join("");
  remaining = remaining.replace(FILLER_RE, "");
  remaining = remaining.replace(/\s{2,}/g, " ").trim();
  remaining = remaining.replace(/^在\s*/, "");
  remaining = remaining.replace(EDGE_RE, "");
  return remaining || "提醒";
}

function missingTimeQuestion(original: string): string {
  if (VAGUE_RE.test(original)) {
    return `「${original}」里的时间太模糊了，请给我一个具体时间，例如「明天上午九点」或「三天后」。`;
  }
  if (DATE_HINT_RE.test(original)) {
    return `「${original}」没有说具体几点。请补充时刻，例如「明天上午九点」或「下周一早上九点」。`;
  }
  return "我没找到具体时间。请说「三天后」「明天上午九点」或「每周一早上九点」这样的时间。";
}

function parseReminderImpl(
  text: string,
  nowEpochUs: number,
  zone: ZoneSpec,
): ReminderSpec {
  const original = (text || "").trim();
  if (!original) {
    clarify("要提醒你做什么？请说具体时间与内容，例如「明天上午九点提醒我开会」。");
  }
  const nowMs = Math.floor(nowEpochUs / 1000);
  const clockZone = zoneClock(nowMs, zone);
  const wallNow = clockZone.wallNow;

  const delayMatch = search(DELAY_RE, original);
  const dailyMatch = search(REPEAT_DAILY_RE, original);
  const weeklyMatch = search(REPEAT_WEEKLY_RE, original);
  const monthlyMatch = search(MONTHLY_RE, original);
  const relMatch = search(REL_DAY_RE, original);
  const weekdayMatch = search(WEEKDAY_RE, original);
  const absMatch = search(ABS_DATE_RE, original);
  const monthDayMatch = absMatch ? null : search(CN_MONTH_DAY_RE, original);
  // 「每月N号」：明确拒绝，绝不静默落成 today/tomorrow。
  if (monthlyMatch) {
    clarify(
      `暂不支持每月重复（「${monthlyMatch.text}」）。请改成「每周一上午九点」，或先建一条一次性提醒。`,
    );
  }
  // 日期/重复词不能参与时刻解析：否则「周一九点」会被读成「一九点」。
  const skipSpans = [
    dailyMatch, weeklyMatch, relMatch, weekdayMatch, absMatch, monthDayMatch,
  ].filter((m): m is Match => m !== null).map((m) => m.span);
  const clock = extractClock(original, skipSpans);

  const base: ReminderSpec = {
    title: "",
    run_at_epoch_us: 0,
    repeat_kind: "once",
    weekday: null,
    hour: null,
    minute: null,
    time_text: "",
    source_text: original,
    lead_minutes: 0,
  };

  // 1) 相对延迟：X 秒/分/小时/天后（一次性）
  if (delayMatch && !dailyMatch && !weeklyMatch) {
    const seconds = delaySeconds(delayMatch);
    return {
      ...base,
      title: extractTitle(original, [delayMatch.span]),
      run_at_epoch_us: nowEpochUs + Math.round(seconds * 1_000_000),
      time_text: delayMatch.text,
    };
  }

  // 2) 重复规则：每天 / 每周X
  if (dailyMatch || weeklyMatch) {
    const marker = (dailyMatch ?? weeklyMatch) as Match;
    const kind = dailyMatch ? "daily" : "weekly";
    if (clock === null) {
      const example = kind === "daily" ? "「每天上午九点」" : "「每周一上午九点」";
      clarify(`「${marker.text}」要几点提醒？请补充具体时间，例如${example}。`);
    }
    const c = clock as Clock;
    const weekday = weeklyMatch
      ? (WEEKDAY_INDEX[weeklyMatch.groups.wd as string] as number)
      : null;
    const runWall = firstRunWall(wallNow, c.hour, c.minute, {
      repeatKind: kind,
      weekday,
    });
    return {
      ...base,
      title: extractTitle(original, [marker.span, c.span]),
      run_at_epoch_us: clockZone.instantOfWall(runWall) * 1000,
      repeat_kind: kind,
      weekday,
      hour: c.hour,
      minute: c.minute,
      time_text: `${marker.text}${c.raw}`,
    };
  }

  // 2.5) 绝对日期：「12月25日上午九点」「2026-12-25 09:00」
  const dateMatch = absMatch ?? monthDayMatch;
  if (dateMatch !== null) {
    if (clock === null) clarify(missingTimeQuestion(original));
    const c = clock as Clock;
    const rawDate = dateMatch.text;
    const [year, month, day] = absMatch !== null
      ? resolveAbsDate(absMatch, rawDate)
      : resolveMonthDay(dateMatch, wallNow, rawDate);
    const runWall = wallOf(year, month, day, c.hour, c.minute);
    const runMs = clockZone.instantOfWall(runWall);
    if (runMs <= nowMs) {
      clarify(`「${rawDate} ${c.raw}」已经过去了，请换一个未来的时间。`);
    }
    return {
      ...base,
      title: extractTitle(original, [dateMatch.span, c.span]),
      run_at_epoch_us: runMs * 1000,
      hour: c.hour,
      minute: c.minute,
      time_text: `${rawDate}${c.raw}`,
    };
  }

  // 3) 一次性：相对日期 / 星期几 + 时刻，或只有时刻
  if (clock === null) clarify(missingTimeQuestion(original));
  const c = clock as Clock;
  const spans: Span[] = [c.span];
  let runWall: number;
  let timeText: string;
  if (relMatch) {
    const offset = REL_OFFSET[relMatch.groups.day as string] as number;
    runWall = firstRunWall(wallNow, c.hour, c.minute, {
      repeatKind: "once",
      relOffset: offset,
    });
    spans.push(relMatch.span);
    timeText = `${relMatch.text}${c.raw}`;
  } else if (weekdayMatch) {
    const weekday = WEEKDAY_INDEX[weekdayMatch.groups.wd as string] as number;
    runWall = firstRunWall(wallNow, c.hour, c.minute, {
      repeatKind: "once",
      weekday,
      weekPrefix: weekdayMatch.groups.prefix ?? null,
    });
    spans.push(weekdayMatch.span);
    timeText = `${weekdayMatch.text}${c.raw}`;
  } else {
    if (DATE_LIKE_RE.test(original)) {
      clarify(
        `「${original}」里的日期我没认出来。请用完整日期，例如「12月25日上午九点」或「2026-12-25 09:00」。`,
      );
    }
    runWall = firstRunWall(wallNow, c.hour, c.minute, { repeatKind: "once" });
    timeText = c.raw;
  }
  return {
    ...base,
    title: extractTitle(original, spans),
    run_at_epoch_us: clockZone.instantOfWall(runWall) * 1000,
    hour: c.hour,
    minute: c.minute,
    time_text: timeText,
  };
}

export function parseReminder(
  text: string,
  nowEpochUs: number,
  zone: ZoneSpec,
): ReminderSpec {
  // 提前量在主解析之外单独提取：事件时刻仍按句中时间算，
  // lead_minutes 只影响响铃时刻；命中的短语从标题里摘掉。
  const spec = parseReminderImpl(text, nowEpochUs, zone);
  const [lead, phrase] = extractLead(text || "");
  if (lead <= 0) return spec;
  let title = spec.title;
  if (phrase && title.includes(phrase)) {
    title = title.replace(phrase, " ").replace(EDGE_RE, "").trim() || spec.title;
  }
  return { ...spec, lead_minutes: lead, title };
}

// ---------------------------------------------------------------------------
// JSON dispatch (Space guard layer)
// ---------------------------------------------------------------------------

export interface ReminderTimeRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return; // unbound: envelope bucket carries the call
  if (space !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match the signed envelope space");
  }
}

function parseZone(raw: unknown): ZoneSpec {
  if (typeof raw === "object" && raw !== null) {
    const zone = raw as Record<string, unknown>;
    if (zone.kind === "iana" && typeof zone.name === "string" && zone.name.trim()) {
      return { kind: "iana", name: zone.name.trim() };
    }
    if (zone.kind === "offset" && typeof zone.offset_minutes === "number" &&
      Number.isFinite(zone.offset_minutes)) {
      return { kind: "offset", offset_minutes: zone.offset_minutes };
    }
  }
  return fail("bad_params", "zone must be {kind:iana,name} or {kind:offset,offset_minutes}");
}

export function dispatchReminderTime(
  request: ReminderTimeRequest,
): Record<string, unknown> {
  const envelopeSpace = typeof request.space_id === "string"
    ? request.space_id.trim()
    : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = request.params ?? {};
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.reminder_space_id);
  switch (request.method) {
    case "parse_reminder": {
      if (typeof params.text !== "string") fail("bad_params", "text must be a string");
      if (typeof params.now_epoch_us !== "number" ||
        !Number.isFinite(params.now_epoch_us)) {
        fail("bad_params", "now_epoch_us must be a number");
      }
      const spec = parseReminder(
        params.text,
        params.now_epoch_us,
        parseZone(params.zone),
      );
      return { ...spec };
    }
    default:
      return fail(
        "unknown_method",
        `unknown reminder time method: ${String(request.method)}`,
      );
  }
}

// One-shot test transport: request JSON on stdin, envelope JSON on
// stdout. The persistent sidecar host imports the dispatch instead.
const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(readFileSync(0, "utf8")) as ReminderTimeRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchReminderTime(request) }),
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
