// Ported cases from Rakazo packages/core/src/routines/schedule.test.ts
// (Apache-2.0 @1cf4ae3), minus the croner calendar-matching describes
// (nextCronDate*), plus JARVIS dispatch/Space negative tests.
import assert from "node:assert/strict";
import { describe, it } from "node:test";

import {
  clampIntervalAmount,
  cronFromPreset,
  cronIntervalAmounts,
  CRON_INTERVAL_MAX,
  describeCronPreset,
  dispatchRoutinesSchedule,
  formatCron,
  hasMixedOneShotSchedule,
  isOneShotRoutineCrons,
  localizedClock,
  nextUnevenRoutineRunDate,
  ONCE_ROUTINE_CRON,
  polishInterval,
  polishPluralCategory,
  presetFromCron,
  routineScheduleDelayed,
  russianInterval,
  unevenInterval,
} from "./routines-schedule.ts";
import type { CronPreset } from "./routines-schedule.ts";

function preset(partial: Partial<CronPreset> & Pick<CronPreset, "freq">): CronPreset {
  return { n: 3, unit: "minutes", time: "9:00 AM", cron: "", ...partial };
}

describe("cronFromPreset / presetFromCron", () => {
  it("maps everyday language onto cron", () => {
    assert.equal(cronFromPreset(preset({ freq: "Every day", time: "9:00 AM" })), "0 9 * * *");
    assert.equal(cronFromPreset(preset({ freq: "Weekdays", time: "8:00 AM" })), "0 8 * * 1-5");
    assert.equal(cronFromPreset(preset({ freq: "Every week", time: "9:00 AM" })), "0 9 * * 1");
    assert.equal(cronFromPreset(preset({ freq: "Every month", time: "12:00 PM" })), "0 12 1 * *");
    assert.equal(cronFromPreset(preset({ freq: "Every hour" })), "0 * * * *");
    assert.equal(cronFromPreset(preset({ freq: "Every day", time: "12:00 AM" })), "0 0 * * *");
    assert.equal(
      cronFromPreset(preset({ freq: "Interval", n: 15, unit: "minutes" })),
      "*/15 * * * *",
    );
    assert.equal(cronFromPreset(preset({ freq: "Interval", n: 3, unit: "days" })), "0 0 */3 * *");
    assert.equal(
      cronFromPreset(preset({ freq: "Advanced", cron: ONCE_ROUTINE_CRON })),
      ONCE_ROUTINE_CRON,
    );
  });

  it("round-trips named presets and falls back to Advanced", () => {
    for (const input of [
      preset({ freq: "Every hour" }),
      preset({ freq: "Every day", time: "6:00 PM" }),
      preset({ freq: "Weekdays", time: "7:00 AM" }),
      preset({ freq: "Every week", time: "9:00 AM" }),
      preset({ freq: "Every month", time: "12:00 PM" }),
      preset({ freq: "Interval", n: 10, unit: "minutes" }),
      preset({ freq: "Interval", n: 2, unit: "days" }),
    ]) {
      assert.equal(presetFromCron(cronFromPreset(input)).freq, input.freq);
    }
    assert.equal(presetFromCron("0 9 * * 0").freq, "Advanced");
    assert.equal(presetFromCron("30 14 15 * *").freq, "Advanced");
    assert.equal(presetFromCron(ONCE_ROUTINE_CRON).cron, ONCE_ROUTINE_CRON);
  });
});

describe("formatCron", () => {
  it("shows a human schedule instead of the expression", () => {
    assert.equal(formatCron("0 9 * * 1"), "Every Monday at 9:00 AM");
    assert.equal(formatCron("0 8 * * 1-5"), "Weekdays at 8:00 AM");
    assert.equal(formatCron("*/15 * * * *"), "Every 15 minutes");
    assert.equal(formatCron(ONCE_ROUTINE_CRON), "One-time");
    assert.equal(formatCron("0 6 * * 6,0"), "Weekends at 6:00 AM");
    assert.equal(
      formatCron("0 9 * * 1,3,5"),
      "Every Monday, Wednesday and Friday at 9:00 AM",
    );
    assert.equal(formatCron("0 9 15 * *"), "Monthly on the 15th at 9:00 AM");
    assert.equal(formatCron("15 * * * *"), "Every hour at :15");
    assert.equal(formatCron("43 */2 * * *"), "Every 2 hours at :43");
    assert.equal(formatCron("15 */5 * * *"), "Cron 15 */5 * * *");
    assert.equal(formatCron("0 9 * * MON"), "Cron 0 9 * * MON");
    assert.deepEqual(describeCronPreset(preset({ freq: "Every hour" })), {
      lead: "Every hour",
      detail: "",
    });
  });

  it("keeps Russian/Polish interval forms", () => {
    assert.deepEqual(russianInterval(1, "minutes"), { lead: "Каждую", detail: "минуту" });
    assert.deepEqual(russianInterval(5, "minutes"), { lead: "Каждые", detail: "5 минут" });
    assert.deepEqual(polishInterval(2, "days"), { lead: "Co", detail: "2 dni" });
    assert.equal(polishPluralCategory(1), "one");
    assert.equal(polishPluralCategory(22), "few");
    assert.equal(polishPluralCategory(112), "many");
    assert.equal(polishPluralCategory(-1.5), "other");
  });

  it("localizedClock preserves invalid input", () => {
    for (const bad of ["invalid", "25:00", "9:60 PM", "0:30 AM", "13:00 PM", ""]) {
      assert.equal(localizedClock(bad, "es"), bad);
    }
    assert.equal(localizedClock("9:00 PM", "es"), "21:00");
  });
});

describe("one-shot classification and interval amounts", () => {
  it("is one-shot only for a single @once schedule", () => {
    assert.equal(isOneShotRoutineCrons([ONCE_ROUTINE_CRON]), true);
    assert.equal(isOneShotRoutineCrons([ONCE_ROUTINE_CRON, "0 9 * * *"]), false);
    assert.equal(hasMixedOneShotSchedule([ONCE_ROUTINE_CRON, "0 9 * * *"]), true);
    assert.equal(hasMixedOneShotSchedule(["0 9 * * *"]), false);
  });

  it("clamps amounts to the unit range", () => {
    assert.equal(clampIntervalAmount(45, "hours"), 15);
    assert.equal(clampIntervalAmount(45, "days"), 30);
    assert.equal(clampIntervalAmount(45, "minutes"), 45);
    assert.deepEqual(cronIntervalAmounts("hours", 4), [1, 2, 3, 4, 5, 10, 15]);
    assert.equal(cronIntervalAmounts("hours", 45).includes(45), false);
    assert.equal(CRON_INTERVAL_MAX.minutes, 59);
  });
});

describe("anchored uneven intervals", () => {
  it("keeps consecutive fires at a fixed gap", () => {
    let anchor = new Date("2026-01-01T00:00:00Z");
    for (const iso of [
      "2026-01-01T00:45:00.000Z",
      "2026-01-01T01:30:00.000Z",
      "2026-01-01T02:15:00.000Z",
    ]) {
      anchor = nextUnevenRoutineRunDate("*/45 * * * *", anchor, anchor, "UTC") as Date;
      assert.equal(anchor.toISOString(), iso);
    }
    let day = new Date("2026-01-01T00:00:00Z");
    for (const iso of ["2026-01-31T00:00:00.000Z", "2026-03-02T00:00:00.000Z"]) {
      day = nextUnevenRoutineRunDate("0 0 */30 * *", day, day, "UTC") as Date;
      assert.equal(day.toISOString(), iso);
    }
  });

  it("returns a day interval to midnight after a skipped hour (Africa/Cairo)", () => {
    let anchor = new Date("2026-04-21T22:00:00Z");
    const runs: string[] = [];
    for (let i = 0; i < 4; i++) {
      anchor = nextUnevenRoutineRunDate(
        "0 0 */2 * *",
        anchor,
        anchor,
        "Africa/Cairo",
      ) as Date;
      runs.push(anchor.toISOString());
    }
    assert.deepEqual(runs, [
      "2026-04-23T22:00:00.000Z",
      "2026-04-25T21:00:00.000Z",
      "2026-04-27T21:00:00.000Z",
      "2026-04-29T21:00:00.000Z",
    ]);
  });

  it("keeps calendar-day catch-up in phase across DST", () => {
    assert.equal(
      nextUnevenRoutineRunDate(
        "0 0 */2 * *",
        new Date("2026-03-05T05:00:00Z"),
        new Date("2026-03-10T12:00:00Z"),
        "America/New_York",
      )?.toISOString(),
      "2026-03-11T04:00:00.000Z",
    );
    assert.equal(
      nextUnevenRoutineRunDate(
        "0 0 */2 * *",
        new Date("2026-01-31T00:00:00Z"),
        new Date("2026-01-31T00:00:00Z"),
        "Mars/Olympus",
      )?.toISOString(),
      "2026-02-02T00:00:00.000Z",
    );
  });

  it("even/calendar schedules return null, never a guessed match", () => {
    const now = new Date("2026-01-01T00:00:00Z");
    for (const cron of ["*/15 * * * *", "0 */6 * * *", "0 0 */1 * *", "0 9 * * 1-5", "*/90 * * * *"]) {
      assert.equal(nextUnevenRoutineRunDate(cron, now, now, "UTC"), null, cron);
      assert.equal(unevenInterval(cron), undefined, cron);
    }
    assert.equal(unevenInterval("*/45 * * * *")?.n, 45);
  });
});

describe("routineScheduleDelayed", () => {
  it("allows normal dispatch latency, flags stale dispatch", () => {
    const now = 1_000_000_000;
    assert.equal(routineScheduleDelayed({ active: true, nextRunAt: now - 60_000 }, now), false);
    assert.equal(routineScheduleDelayed({ active: true, nextRunAt: now - 600_000 }, now), true);
    assert.equal(routineScheduleDelayed({ active: false, nextRunAt: now - 600_000 }, now), false);
    assert.equal(routineScheduleDelayed({ active: true, nextRunAt: null }, now), false);
  });
});

describe("dispatch Space fence", () => {
  it("refuses missing space, cross-space routine, unknown method", () => {
    assert.throws(
      () => dispatchRoutinesSchedule({ space_id: "", method: "format_cron", params: { cron: "0 9 * * *" } }),
      /space_id is required/,
    );
    assert.throws(
      () =>
        dispatchRoutinesSchedule({
          space_id: "space-a",
          method: "format_cron",
          params: { cron: "0 9 * * *", routine_space_id: "space-b" },
        }),
      /another Space/,
    );
    assert.throws(
      () => dispatchRoutinesSchedule({ space_id: "space-a", method: "nope", params: {} }),
      /unknown routines schedule method/,
    );
    assert.throws(
      () =>
        dispatchRoutinesSchedule({
          space_id: "space-a",
          method: "cron_from_preset",
          params: { preset: { freq: "Whenever" } },
        }),
      /unknown preset freq/,
    );
  });

  it("dispatches ops with matching space", () => {
    assert.deepEqual(
      dispatchRoutinesSchedule({
        space_id: "space-a",
        method: "cron_from_preset",
        params: {
          preset: { freq: "Weekdays", time: "8:00 AM" },
          routine_space_id: "space-a",
        },
      }),
      { cron: "0 8 * * 1-5" },
    );
    const uneven = dispatchRoutinesSchedule({
      space_id: "global_legacy",
      method: "next_uneven_run",
      params: {
        cron: "*/45 * * * *",
        anchor_ms: Date.parse("2026-01-01T00:00:00Z"),
        now_ms: Date.parse("2026-01-01T00:00:00Z"),
        timezone: "UTC",
      },
    });
    assert.equal(uneven.uneven, true);
    assert.equal(uneven.next_ms, Date.parse("2026-01-01T00:45:00Z"));
  });
});

describe("dispatch judgement (fourth batch)", () => {
  const H = 3_600_000;
  it("missed_run: due / catch_up_once within 1.5 intervals / skip beyond", () => {
    const call = (params: Record<string, unknown>) =>
      dispatchRoutinesSchedule({ space_id: "space-a", method: "missed_run", params });
    assert.deepEqual(call({ next_run_ms: null, now_ms: 10 * H, interval_ms: H }), { decision: "due" });
    assert.deepEqual(call({ next_run_ms: 10 * H, now_ms: 10 * H, interval_ms: H }), { decision: "due" });
    assert.deepEqual(call({ next_run_ms: 10 * H, now_ms: 11 * H, interval_ms: H }), { decision: "catch_up_once" });
    assert.deepEqual(call({ next_run_ms: 10 * H, now_ms: 11.5 * H, interval_ms: H }), { decision: "catch_up_once" });
    assert.deepEqual(call({ next_run_ms: 10 * H, now_ms: 12 * H, interval_ms: H }), { decision: "skip" });
    assert.deepEqual(call({ next_run_ms: 10 * H, now_ms: 99 * H, interval_ms: null }), { decision: "catch_up_once" });
  });

  it("execution_window: day, cross-night, all-day, bad data in-window with reason", () => {
    const call = (params: Record<string, unknown>) =>
      dispatchRoutinesSchedule({ space_id: "space-a", method: "execution_window", params });
    const at = (hh: number) => Date.parse(`2026-01-05T${String(hh).padStart(2, "0")}:00:00Z`);
    assert.deepEqual(call({ window_start: "08:00", window_end: "22:00", timezone: "UTC", moment_ms: at(9) }), { in_window: true, reason: "ok" });
    assert.deepEqual(call({ window_start: "08:00", window_end: "22:00", timezone: "UTC", moment_ms: at(23) }), { in_window: false, reason: "ok" });
    assert.equal(call({ window_start: "22:00", window_end: "06:00", timezone: "UTC", moment_ms: at(23) }).in_window, true);
    assert.equal(call({ window_start: "22:00", window_end: "06:00", timezone: "UTC", moment_ms: at(5) }).in_window, true);
    assert.equal(call({ window_start: "22:00", window_end: "06:00", timezone: "UTC", moment_ms: at(12) }).in_window, false);
    assert.deepEqual(call({ window_start: "08:00", window_end: "08:00", timezone: "UTC", moment_ms: at(3) }), { in_window: true, reason: "all_day" });
    assert.deepEqual(call({ window_start: "bad", window_end: "22:00", timezone: "UTC", moment_ms: at(3) }), { in_window: true, reason: "invalid_window" });
    assert.deepEqual(call({ window_start: "08:00", window_end: "22:00", timezone: "No/Such_Zone", moment_ms: at(3) }), { in_window: true, reason: "invalid_timezone" });
    // Zone matters: 01:00Z is 09:00 in Asia/Shanghai.
    assert.equal(call({ window_start: "08:00", window_end: "22:00", timezone: "Asia/Shanghai", moment_ms: at(1) }).in_window, true);
  });

  it("condition_allows: weekday/weekend/empty, bad zone falls back to UTC", () => {
    const call = (params: Record<string, unknown>) =>
      dispatchRoutinesSchedule({ space_id: "space-a", method: "condition_allows", params });
    const mon = Date.parse("2026-01-05T12:00:00Z"); // Monday
    const sat = Date.parse("2026-01-03T12:00:00Z"); // Saturday
    assert.deepEqual(call({ condition: "weekday", timezone: "UTC", moment_ms: mon }), { allowed: true });
    assert.deepEqual(call({ condition: "weekday", timezone: "UTC", moment_ms: sat }), { allowed: false });
    assert.deepEqual(call({ condition: "weekend", timezone: "UTC", moment_ms: sat }), { allowed: true });
    assert.deepEqual(call({ condition: "", timezone: "UTC", moment_ms: sat }), { allowed: true });
    assert.deepEqual(call({ condition: "weekday", timezone: "No/Such_Zone", moment_ms: mon }), { allowed: true });
  });

  it("cross-space dispatch judgement is refused", () => {
    assert.throws(
      () => dispatchRoutinesSchedule({
        space_id: "space-a", method: "missed_run",
        params: { next_run_ms: 0, now_ms: 1, interval_ms: 1, routine_space_id: "space-b" },
      }),
      /another Space/,
    );
    assert.throws(
      () => dispatchRoutinesSchedule({ space_id: "", method: "missed_run", params: { now_ms: 1 } }),
      /space_id is required/,
    );
  });
});
