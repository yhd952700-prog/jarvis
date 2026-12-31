import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchLifeCare,
} from "./life-care-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchLifeCare({
    space_id: "space-a", method: "life_care", params,
  });
}

test("space and day gates", () => {
  assert.deepEqual(
    call({ phase: "space", space_kind: "blank" }),
    { action: "refuse_space" });
  assert.deepEqual(
    call({ phase: "space", space_kind: "ok" }), { action: "ok" });
  assert.deepEqual(
    call({ phase: "day", ok: false }), { action: "refuse_day" });
  assert.deepEqual(
    call({ phase: "day", ok: true, year: 2025, month: 2, day: 28 }),
    { action: "ok", year: 2025, month: 2, day: 28, iso: "2025-02-28" });
});

test("threshold and text gates", () => {
  assert.deepEqual(
    call({ phase: "thresholds", stale_lt_1: true, min_lt_0: null }),
    { action: "refuse_thresholds" });
  assert.deepEqual(
    call({ phase: "thresholds", stale_lt_1: false, min_lt_0: true }),
    { action: "refuse_thresholds" });
  assert.deepEqual(
    call({ phase: "thresholds", stale_lt_1: false, min_lt_0: false }),
    { action: "ok" });
  assert.deepEqual(
    call({ phase: "text", field: "name", empty: true }),
    { action: "refuse_text_empty", limit: 100 });
  assert.deepEqual(
    call({ phase: "text", field: "relation", empty: true }),
    { action: "ok", limit: 50 });
});

test("annual recurrence leap fallback and lead window", () => {
  const annual = call({
    phase: "annual", origin_month: 2, origin_day: 29,
    now_year: 2025, now_month: 2, now_day: 25, year_offset: 0,
  });
  assert.equal(annual.iso, "2025-02-28");
  assert.equal(annual.days_left, 3);
  const leap = call({
    phase: "annual", origin_month: 2, origin_day: 29,
    now_year: 2024, now_month: 2, now_day: 25, year_offset: 0,
  });
  assert.equal(leap.iso, "2024-02-29");
  assert.deepEqual(
    call({ phase: "lead", days_left: 3, lead: "7" }),
    { action: "include" });
  assert.deepEqual(
    call({ phase: "lead", days_left: 3, lead: "2" }),
    { action: "skip" });
  assert.deepEqual(
    call({ phase: "lead", days_left: -1, lead: null }),
    { action: "skip" });
});

test("stale cooldown and find", () => {
  assert.deepEqual(
    call({ phase: "cooled", reminded_truthy: false,
           delta_ge_min: null }),
    { action: "ok", cooled: true });
  assert.deepEqual(
    call({ phase: "cooled", reminded_truthy: true,
           delta_ge_min: false }),
    { action: "ok", cooled: false });
  assert.deepEqual(
    call({ phase: "stale", idle_ge_stale: true, cooled: false }),
    { action: "skip" });
  assert.deepEqual(
    call({ phase: "find", matches: [false, true] }),
    { action: "found", index: 1 });
  assert.deepEqual(
    call({ phase: "find", matches: [] }),
    { action: "refuse_missing" });
});

test("space guard and unknown phase fail closed", () => {
  assert.throws(
    () => dispatchLifeCare({
      space_id: "space-a", method: "life_care",
      params: { phase: "space", space_kind: "ok",
                space_id: "space-b" },
    }), /does not match/);
  assert.throws(() => call({ phase: "nope" }), /unknown life care phase/);
});
