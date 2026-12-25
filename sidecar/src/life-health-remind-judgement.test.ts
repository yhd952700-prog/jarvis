import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchHealthRemind,
} from "./life-health-remind-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchHealthRemind({
    space_id: "space-a", method: "health_remind", params,
  });
}

function timeFact(hour: number, minute: number) {
  return {
    len: 5, colon: true, mask: 15,
    hour_tens_ascii: true, minute_tens_ascii: true,
    hour, minute,
  };
}

test("space and kind gates", () => {
  assert.deepEqual(
    call({ phase: "space", space_kind: "blank" }),
    { action: "refuse_space" });
  assert.deepEqual(
    call({ phase: "space", space_kind: "ok" }), { action: "ok" });
  assert.deepEqual(
    call({ phase: "kind", eq: [true, false, false] }),
    { action: "ok" });
  assert.deepEqual(
    call({ phase: "kind", eq: [false, false, false] }),
    { action: "refuse_kind" });
});

test("times shape dedupe and sort", () => {
  assert.deepEqual(
    call({ phase: "times", present: false, items: [] }),
    { action: "refuse_times" });
  assert.deepEqual(
    call({
      phase: "times", present: true,
      items: [timeFact(20, 0), timeFact(8, 0), timeFact(20, 0)],
    }),
    { action: "ok", order: [1, 0] });
  assert.deepEqual(
    call({
      phase: "times", present: true, items: [timeFact(24, 0)],
    }),
    { action: "refuse_times" });
  assert.deepEqual(
    call({
      phase: "times", present: true, items: [timeFact(8, 60)],
    }),
    { action: "refuse_times" });
  assert.deepEqual(
    call({
      phase: "time_one",
      item: {
        len: 4, colon: true, mask: 7,
        hour_tens_ascii: true, minute_tens_ascii: true,
        hour: null, minute: 0,
      },
    }),
    { action: "refuse_time" });
  assert.deepEqual(
    call({ phase: "time_one", item: timeFact(23, 59) }),
    { action: "ok" });
});

test("weekdays dedupe sort range and label limit", () => {
  assert.deepEqual(
    call({ phase: "weekdays", values: ["4", "0", "4", "2"] }),
    { action: "ok", days: [0, 2, 4] });
  assert.deepEqual(
    call({ phase: "weekdays", values: ["7"] }),
    { action: "refuse_weekdays" });
  assert.deepEqual(
    call({ phase: "weekdays", values: ["-1"] }),
    { action: "refuse_weekdays" });
  assert.deepEqual(
    call({ phase: "label", empty: true, length: 0 }),
    { action: "refuse_label" });
  assert.deepEqual(
    call({ phase: "label", empty: false, length: 250 }),
    { action: "ok", limit: 200, keep: 200 });
});

test("day weekday computation", () => {
  // 2026-12-21 Monday, 1970-01-01 Thursday,
  // 2000-01-01 Saturday, 2024-02-29 Thursday.
  assert.deepEqual(
    call({ phase: "day", ok: true, year: 2026, month: 12, day: 21 }),
    { action: "ok", weekday: 0 });
  assert.deepEqual(
    call({ phase: "day", ok: true, year: 1970, month: 1, day: 1 }),
    { action: "ok", weekday: 3 });
  assert.deepEqual(
    call({ phase: "day", ok: true, year: 2000, month: 1, day: 1 }),
    { action: "ok", weekday: 5 });
  assert.deepEqual(
    call({ phase: "day", ok: true, year: 2024, month: 2, day: 29 }),
    { action: "ok", weekday: 3 });
  assert.deepEqual(
    call({ phase: "day", ok: false }), { action: "refuse_day" });
});

test("due selection ordering and ack/delete verdicts", () => {
  const out = call({
    phase: "due", weekday: 0,
    rows: [
      {
        space_eq: true, active: true, weekdays: [0],
        times: [
          { hour: 9, minute: 0, acked: false },
          { hour: 7, minute: 30, acked: true },
        ],
      },
      {
        space_eq: true, active: true, weekdays: [1],
        times: [{ hour: 6, minute: 0, acked: false }],
      },
      {
        space_eq: false, active: true, weekdays: [0],
        times: [{ hour: 5, minute: 0, acked: false }],
      },
      {
        space_eq: true, active: true, weekdays: [0],
        times: [{ hour: 8, minute: 0, acked: false }],
      },
    ],
  });
  assert.deepEqual(out, {
    action: "ok",
    due: [{ row: 3, time: 0 }, { row: 0, time: 0 }],
  });
  assert.deepEqual(
    call({ phase: "find", matches: [false, true] }),
    { action: "found", index: 1 });
  assert.deepEqual(
    call({ phase: "find", matches: [] }),
    { action: "refuse_missing" });
  assert.deepEqual(
    call({ phase: "ack_dedupe", exists: true }),
    { action: "skip" });
  assert.deepEqual(
    call({ phase: "ack_dedupe", exists: false }),
    { action: "append" });
  assert.deepEqual(
    call({
      phase: "delete",
      schedules: [true, false], acks: [false, true],
    }),
    {
      action: "ok", keep_schedules: [1], keep_acks: [0],
      removed: 1,
    });
  assert.deepEqual(
    call({ phase: "select", matches: [true, false, true] }),
    { action: "ok", indices: [0, 2], count: 2 });
});

test("space guard and unknown phase fail closed", () => {
  assert.throws(
    () => dispatchHealthRemind({
      space_id: "space-a", method: "health_remind",
      params: {
        phase: "space", space_kind: "ok",
        health_remind_space_id: "space-b",
      },
    }), /does not match/);
  assert.throws(
    () => call({ phase: "nope" }),
    /unknown health remind phase/);
  assert.throws(
    () => call({ phase: "kind", eq: [true] }), /incomplete/);
});
