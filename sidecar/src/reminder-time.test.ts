import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchReminderTime,
  parseReminder,
  ReminderTimeError,
} from "./reminder-time.ts";

// Fixed now: 2026-12-19T04:00:00Z = Shanghai Sat 12:00, Tijuana Fri 20:00.
const NOW_US = Date.UTC(2026, 11, 19, 4, 0, 0) * 1000;
const SHANGHAI = { kind: "iana", name: "Asia/Shanghai" } as const;
const TIJUANA = { kind: "iana", name: "America/Tijuana" } as const;

function runAtIso(text: string, zone: typeof SHANGHAI | typeof TIJUANA): string {
  const spec = parseReminder(text, NOW_US, zone);
  return new Date(spec.run_at_epoch_us / 1000).toISOString();
}

test("parses relative delay, relative day and clock-only phrases", () => {
  assert.equal(runAtIso("3天后提醒我开会", SHANGHAI), "2026-12-22T04:00:00.000Z");
  assert.equal(runAtIso("半小时后提醒我喝水", SHANGHAI), "2026-12-19T04:30:00.000Z");
  // 明天下午三点 Shanghai = 07:00Z; Tijuana 明天 is a day later in UTC terms.
  assert.equal(runAtIso("明天下午三点提醒我开会", SHANGHAI), "2026-12-20T07:00:00.000Z");
  assert.equal(runAtIso("明天下午三点提醒我开会", TIJUANA), "2026-12-19T23:00:00.000Z");
  const spec = parseReminder("明天下午三点提醒我开会", NOW_US, SHANGHAI);
  assert.equal(spec.title, "开会");
  assert.equal(spec.repeat_kind, "once");
  assert.equal(spec.hour, 15);
  assert.equal(spec.time_text, "明天下午三点");
});

test("parses daily/weekly repeat and weekday prefixes", () => {
  const daily = parseReminder("每天十点提醒我喝水", NOW_US, SHANGHAI);
  assert.equal(daily.repeat_kind, "daily");
  // Shanghai 12:00 already past 10:00 -> tomorrow 10:00 local = 02:00Z.
  assert.equal(new Date(daily.run_at_epoch_us / 1000).toISOString(),
    "2026-12-20T02:00:00.000Z");
  const weekly = parseReminder("每周一早上九点提醒我周会", NOW_US, SHANGHAI);
  assert.equal(weekly.repeat_kind, "weekly");
  assert.equal(weekly.weekday, 0);
  assert.equal(new Date(weekly.run_at_epoch_us / 1000).toISOString(),
    "2026-12-21T01:00:00.000Z");
  assert.equal(runAtIso("下周一上午九点提醒我", SHANGHAI), "2026-12-21T01:00:00.000Z");
  assert.equal(runAtIso("下下周三下午两点提醒我", SHANGHAI), "2026-12-30T06:00:00.000Z");
});

test("parses absolute/month-day dates and lead time; refuses ambiguity", () => {
  assert.equal(runAtIso("12月25日上午九点提醒我圣诞", SHANGHAI),
    "2026-12-25T01:00:00.000Z");
  assert.equal(runAtIso("2026-12-25 09:00提醒我", SHANGHAI),
    "2026-12-25T01:00:00.000Z");
  const lead = parseReminder("提前10分钟提醒我明天下午三点开会", NOW_US, SHANGHAI);
  assert.equal(lead.lead_minutes, 10);
  assert.equal(lead.title, "开会");
  for (const text of ["明天提醒我开会", "晚点提醒我", "每月5号上午九点提醒我",
    "12月18日上午九点提醒我", "明天25点提醒我", ""]) {
    assert.throws(
      () => parseReminder(text, NOW_US, SHANGHAI),
      (error: unknown) => error instanceof ReminderTimeError &&
        error.reason === "needs_clarification",
      text,
    );
  }
});

test("dispatch enforces the Space envelope guard", () => {
  const ok = dispatchReminderTime({
    space_id: "space-a",
    method: "parse_reminder",
    params: {
      text: "明天下午三点提醒我开会",
      now_epoch_us: NOW_US,
      zone: { kind: "iana", name: "Asia/Shanghai" },
      reminder_space_id: "space-a",
    },
  });
  assert.equal(ok.title, "开会");
  for (const params of [
    { space_id: "space-b" },
    { reminder_space_id: "space-b" },
  ]) {
    assert.throws(
      () => dispatchReminderTime({
        space_id: "space-a",
        method: "parse_reminder",
        params: {
          text: "明天下午三点提醒我开会",
          now_epoch_us: NOW_US,
          zone: { kind: "offset", offset_minutes: 480 },
          ...params,
        },
      }),
      (error: unknown) => error instanceof ReminderTimeError &&
        error.reason === "space_mismatch",
    );
  }
  assert.throws(
    () => dispatchReminderTime({ method: "parse_reminder", params: {} }),
    (error: unknown) => error instanceof ReminderTimeError &&
      error.reason === "space_missing",
  );
  // Unbound bucket carries the call but grants nothing.
  const unbound = dispatchReminderTime({
    space_id: "global_legacy",
    method: "parse_reminder",
    params: {
      text: "3天后提醒我开会",
      now_epoch_us: NOW_US,
      zone: { kind: "offset", offset_minutes: 0 },
    },
  });
  assert.equal(unbound.repeat_kind, "once");
});
