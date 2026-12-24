import assert from "node:assert/strict";
import test from "node:test";

import {
  LifeTripsCoreError,
  dispatchLifeTrips,
} from "./life-trips-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchLifeTrips({
    space_id: "s1",
    method: "create_trip",
    params,
  });
}

test("gate verdicts", () => {
  assert.deepEqual(call({ phase: "space", empty: true }),
    { action: "refuse_space" });
  assert.deepEqual(call({ phase: "space", empty: false }),
    { action: "proceed" });
  assert.deepEqual(
    call({ phase: "currency", length_ok: true, alpha: false }),
    { action: "refuse_currency" });
  assert.deepEqual(
    call({ phase: "currency", length_ok: true, alpha: true }),
    { action: "proceed" });
  assert.deepEqual(call({ phase: "day", outcome: "invalid" }),
    { action: "refuse_parse" });
  assert.deepEqual(call({ phase: "window", before: true }),
    { action: "refuse_window" });
  assert.deepEqual(call({ phase: "window", before: false }),
    { action: "proceed" });
  assert.deepEqual(call({ phase: "text", empty: false }),
    { action: "proceed", limit: 200 });
  assert.deepEqual(call({ phase: "slice" }),
    { action: "proceed", limit: 100 });
  assert.deepEqual(
    call({ phase: "kind", kind_is_str: true, kind: "stay" }),
    { action: "proceed" });
  assert.deepEqual(
    call({ phase: "kind", kind_is_str: true, kind: "bogus" }),
    { action: "refuse_kind" });
  assert.deepEqual(
    call({
      phase: "money", outcome: "ok", negative: true,
      zero: false, allow_zero: true,
    }),
    { action: "refuse_money" });
  assert.deepEqual(
    call({
      phase: "money", outcome: "ok", negative: false,
      zero: true, allow_zero: true,
    }),
    { action: "proceed" });
  assert.deepEqual(call({ phase: "find", found: false }),
    { action: "refuse_find" });
  assert.deepEqual(
    call({
      phase: "probe", outcome: "error",
      error_stage: "summary_probe",
    }),
    { action: "raise", source: "summary_probe" });
});

test("summary verdict", () => {
  assert.deepEqual(call({
    phase: "summary",
    day_diff: 3,
    outside_before: [false, false, false],
    outside_after: [false, false, true],
    conflict_begin_before_end: [
      [false, true, false],
      [false, false, false],
      [false, false, false],
    ],
    conflict_start_before_finish: [
      [false, true, false],
      [false, false, false],
      [false, false, false],
    ],
    booked_truthy: [false, true, false],
    currency_codepoints: [[74, 80, 89], [67, 78, 89]],
  }), {
    action: "summary",
    days: 4,
    outside_indices: [2],
    conflict_pairs: [[0, 1]],
    unbooked: 2,
    currency_order: [1, 0],
    booking_placed: false,
  });
  assert.deepEqual(call({ phase: "list", row_count: 2 }),
    { action: "list", count: 2, booking_placed: false });
});

test("space guard and unknown phase/method refuse", () => {
  assert.throws(
    () => dispatchLifeTrips({
      space_id: "s1",
      method: "create_trip",
      params: { phase: "space", empty: false, space_id: "other" },
    }),
    LifeTripsCoreError,
  );
  assert.throws(() => call({ phase: "nope" }), LifeTripsCoreError);
  assert.throws(
    () => dispatchLifeTrips({
      space_id: "s1", method: "nope", params: {},
    }),
    LifeTripsCoreError,
  );
});
