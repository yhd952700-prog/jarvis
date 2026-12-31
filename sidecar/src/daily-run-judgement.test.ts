import assert from "node:assert/strict";
import test from "node:test";

import { dispatchDailyRun } from "./daily-run-judgement.ts";

function call(method: string, params: Record<string, unknown> = {}) {
  return dispatchDailyRun({ space_id: "global_legacy", method, params });
}
const local = (over: Record<string, unknown> = {}) => ({
  year: 2026, month: 12, day: 22, hour: 2, minute: 59,
  second: 59, microsecond: 999999, fold: 0, ...over,
});
const idx = (value: string) => ({ value });

test("next_run same day before target", () => {
  assert.deepEqual(
    call("next_run", { local: local(), hour: idx("3"), minute: idx("0") }),
    { year: 2026, month: 12, day: 22, hour: 3, minute: 0, fold: 0 },
  );
});

test("next_run at target rolls to next day, leap/month/year", () => {
  assert.deepEqual(
    call("next_run", {
      local: local({ hour: 3, minute: 0, second: 0, microsecond: 0 }),
      hour: idx("3"), minute: idx("0"),
    }),
    { year: 2026, month: 12, day: 23, hour: 3, minute: 0, fold: 0 },
  );
  assert.deepEqual(
    call("next_run", {
      local: local({ year: 2024, month: 2, day: 28, hour: 23 }),
      hour: idx("3"), minute: idx("30"),
    }),
    { year: 2024, month: 2, day: 29, hour: 3, minute: 30, fold: 0 },
  );
  assert.deepEqual(
    call("next_run", {
      local: local({ month: 12, day: 31, hour: 23 }),
      hour: idx("0"), minute: idx("0"),
    }),
    { year: 2027, month: 1, day: 1, hour: 0, minute: 0, fold: 0 },
  );
});

test("next_run validation order and overflow kinds", () => {
  assert.deepEqual(
    call("next_run", { local: local(), hour: idx("24"), minute: idx("99") }),
    { action: "raise_value", message_kind: "hour_range" },
  );
  assert.deepEqual(
    call("next_run", { local: local(), hour: idx("3"), minute: idx("60") }),
    { action: "raise_value", message_kind: "minute_range" },
  );
  assert.deepEqual(
    call("next_run", { local: local(), hour: idx("2147483648"), minute: idx("0") }),
    { action: "raise_overflow", message_kind: "greater_maximum" },
  );
  assert.deepEqual(
    call("next_run", { local: local(), hour: idx("9223372036854775808"), minute: idx("0") }),
    { action: "raise_overflow", message_kind: "int_too_large_c_long" },
  );
  assert.deepEqual(
    call("next_run", {
      errors: { tz: "x" }, local: local(), hour: idx("24"), minute: idx("0"),
    }),
    { action: "raise", source: "tz" },
  );
  assert.deepEqual(
    call("next_run", {
      local: local({ year: 9999, month: 12, day: 31, hour: 23 }),
      hour: idx("3"), minute: idx("0"),
    }),
    { action: "raise_overflow", message_kind: "date_out_of_range" },
  );
});

test("job_key date suffix and seed source", () => {
  assert.deepEqual(
    call("job_key", { date: { year: 2026, month: 1, day: 5 } }),
    { suffix: "2026-01-05" },
  );
  assert.deepEqual(
    call("job_key", { date: { year: 42, month: 1, day: 5 } }),
    { suffix: "0042-01-05" },
  );
  assert.deepEqual(call("seed_source", { now_truthy: true }), { source: "now" });
  assert.deepEqual(call("seed_source", { now_truthy: false }), { source: "scheduler" });
  assert.deepEqual(
    call("seed_source", { errors: { now_bool: "x" }, now_truthy: false }),
    { action: "raise", source: "now_bool" },
  );
});

test("space guard refuses mismatched claim", () => {
  assert.throws(
    () => dispatchDailyRun({
      space_id: "global_legacy", method: "seed_source",
      params: { daily_run_space_id: "other", now_truthy: true },
    }),
    /space/,
  );
});
