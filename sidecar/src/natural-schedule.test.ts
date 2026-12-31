import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchNaturalSchedule,
  NaturalScheduleError,
  parseNaturalSchedule,
} from "./natural-schedule.ts";

test("parses Chinese daily/weekly/weekday/weekend/monthly phrases", () => {
  const cases: Array<[string, string]> = [
    ["每天早上 8 点", "0 8 * * *"],
    ["每天下午 3 点", "0 15 * * *"],
    ["每天晚上 8 点半", "30 20 * * *"],
    ["每天凌晨 1 点", "0 1 * * *"],
    ["每天 9:30", "30 9 * * *"],
    ["每周一三五 9:30", "30 9 * * 1,3,5"],
    ["每周一 9 点", "0 9 * * 1"],
    ["工作日 8:30", "30 8 * * 1-5"],
    ["周末 10 点", "0 10 * * 0,6"],
    ["每月 1 号 9 点", "0 9 1 * *"],
    ["每月 15 号 9 点", "0 9 15 * *"],
    ["每小时", "0 * * * *"],
    ["每小时 15 分", "15 * * * *"],
    ["每 15 分钟", "*/15 * * * *"],
    ["每分钟", "*/1 * * * *"],
    ["早上 8 点", "0 8 * * *"],
    ["0 8 * * *", "0 8 * * *"],
  ];
  for (const [text, cron] of cases) {
    assert.equal(parseNaturalSchedule(text).cron, cron, text);
  }
  assert.equal(
    parseNaturalSchedule("每周一三五 9:30").description,
    "每周一、三、五 09:30 执行",
  );
});

test("parses English phrases", () => {
  const cases: Array<[string, string]> = [
    ["every day at 9am", "0 9 * * *"],
    ["daily at 9:30", "30 9 * * *"],
    ["every weekday at 8:30", "30 8 * * 1-5"],
    ["every weekend at 10am", "0 10 * * 0,6"],
    ["every Monday at 9am", "0 9 * * 1"],
    ["every mon,wed,fri at 9:30", "30 9 * * 1,3,5"],
    ["monthly on the 1st at 9am", "0 9 1 * *"],
    ["every month on day 15 at 9:00", "0 9 15 * *"],
    ["every hour", "0 * * * *"],
    ["every 15 minutes", "*/15 * * * *"],
    ["every minute", "*/1 * * * *"],
  ];
  for (const [text, cron] of cases) {
    assert.equal(parseNaturalSchedule(text).cron, cron, text);
  }
});

test("refuses unrecognised text with the registered hint, never guesses", () => {
  for (const bad of ["明天 9 点", "每天", "", "下周一开会", "每 60 分钟", "每月 32 号 9 点"]) {
    assert.throws(
      () => parseNaturalSchedule(bad),
      (error: unknown) =>
        error instanceof NaturalScheduleError &&
        error.reason === "bad_schedule_text",
      bad,
    );
  }
  assert.throws(() => parseNaturalSchedule("工作日"), /工作日几点/);
  assert.throws(() => parseNaturalSchedule("周末"), /周末几点/);
});

test("dispatch enforces the Space envelope guard", () => {
  const ok = dispatchNaturalSchedule({
    space_id: "space-a",
    method: "parse_natural_schedule",
    params: { text: "周末 10 点", routine_space_id: "space-a" },
  });
  assert.equal(ok.cron, "0 10 * * 0,6");
  assert.throws(
    () =>
      dispatchNaturalSchedule({
        space_id: "space-a",
        method: "parse_natural_schedule",
        params: { text: "周末 10 点", routine_space_id: "space-b" },
      }),
    (error: unknown) =>
      error instanceof NaturalScheduleError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchNaturalSchedule({
        space_id: "space-a",
        method: "parse_natural_schedule",
        params: { text: "周末 10 点", space_id: "space-b" },
      }),
    /space/,
  );
  assert.throws(
    () =>
      dispatchNaturalSchedule({
        method: "parse_natural_schedule",
        params: { text: "周末 10 点" },
      }),
    (error: unknown) =>
      error instanceof NaturalScheduleError &&
      error.reason === "space_missing",
  );
});
