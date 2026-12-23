import assert from "node:assert/strict";
import test from "node:test";

import {
  LifeStudyCoreError,
  dispatchLifeStudy,
} from "./life-study-judgement.ts";

// Facts mirror the Python adapter: probe outcomes,
// the sliced date text and numeric facts only.
// Space, deck, front and back text never cross.
function call(method: string, params: Record<string, unknown>) {
  return dispatchLifeStudy({ space_id: "sp1", method, params });
}
const add = (params: Record<string, unknown>) => call("add_card", params);
const grade = (params: Record<string, unknown>) => call("grade", params);

test("space gate refuses invalid claims", () => {
  assert.deepEqual(
    add({ phase: "space", space_kind: "blank", error_source: null }),
    { action: "refuse_space" },
  );
  assert.deepEqual(
    add({ phase: "space", space_kind: "ok", error_source: "space_probe" }),
    { action: "raise", source: "space_probe" },
  );
  assert.deepEqual(
    add({ phase: "space", space_kind: "ok", error_source: null }),
    { action: "proceed" },
  );
});

test("text gates own the length-slice limits", () => {
  const text = (field: string, empty: boolean) =>
    add({ phase: "text", field, empty, error_source: null });
  assert.deepEqual(text("deck", true), { action: "refuse_text_empty" });
  assert.deepEqual(text("deck", false), { action: "proceed", limit: 100 });
  assert.deepEqual(text("front", false), { action: "proceed", limit: 1000 });
  assert.deepEqual(text("back", false), { action: "proceed", limit: 1000 });
  assert.throws(() => text("nope", false), LifeStudyCoreError);
});

test("day gate parses the legacy ISO forms", () => {
  const day = (sliced: string) =>
    add({ phase: "day", sliced, caught: false, error_source: null });
  assert.deepEqual(day("2026-12-23"), {
    action: "day_ok", year: 2026, month: 12, day: 23, iso: "2026-12-23",
  });
  assert.deepEqual(day("20261223"), {
    action: "day_ok", year: 2026, month: 12, day: 23, iso: "2026-12-23",
  });
  assert.deepEqual(day("2026-W52-3"), {
    action: "day_ok", year: 2026, month: 12, day: 23, iso: "2026-12-23",
  });
  assert.deepEqual(day("2026-W52"), {
    action: "day_ok", year: 2026, month: 12, day: 21, iso: "2026-12-21",
  });
  assert.deepEqual(day("2024-02-29"), {
    action: "day_ok", year: 2024, month: 2, day: 29, iso: "2024-02-29",
  });
  for (const bad of ["2026-02-29", "2026-2-3", "2026-13-01", "0000-01-01",
    "2026-W54-1", "9999-W52-7", "nope", ""]) {
    assert.deepEqual(day(bad), { action: "refuse_day" }, bad);
  }
  assert.deepEqual(
    add({ phase: "day", sliced: null, caught: true, error_source: "day_probe" }),
    { action: "refuse_day" },
  );
  assert.deepEqual(
    add({ phase: "day", sliced: null, caught: false, error_source: "day_probe" }),
    { action: "raise", source: "day_probe" },
  );
});

test("quality gate keeps bool as an int", () => {
  const quality = (facts: Record<string, unknown>) =>
    grade({ phase: "quality", error_source: null, ...facts });
  assert.deepEqual(quality({ is_int: true, in_range: true }),
    { action: "proceed" });
  assert.deepEqual(quality({ is_int: true, in_range: false }),
    { action: "refuse_quality" });
  assert.deepEqual(quality({ is_int: false, in_range: null }),
    { action: "refuse_quality" });
});

test("card lookup and due selection", () => {
  assert.deepEqual(
    grade({ phase: "card_row", found: false, error_source: null }),
    { action: "refuse_card_missing" },
  );
  assert.deepEqual(
    grade({ phase: "card_row", found: true, error_source: null }),
    { action: "proceed" },
  );
  assert.deepEqual(
    call("due_queue", { phase: "due_row", selected: true, error_source: null }),
    { action: "include" },
  );
  assert.deepEqual(
    call("due_queue", { phase: "due_row", selected: false, error_source: null }),
    { action: "exclude" },
  );
  assert.deepEqual(
    call("due_queue", { phase: "due_sort", error_source: null }),
    { action: "sort_due_deck" },
  );
});

const num = (kind: string, value: unknown, special: unknown = null) =>
  ({ kind, value, special });

test("SM-2 transition owns reps interval ease due", () => {
  const transition = (facts: Record<string, unknown>) =>
    grade({ phase: "transition", error_source: null, ...facts });
  // Fresh card, quality 5: reps 1, interval 1, ease 2.6.
  assert.deepEqual(transition({
    quality: 5, year: 2026, month: 12, day: 23,
    reps: num("int", "0"), interval: num("int", "0"),
    ease: num("float", 2.5),
  }), {
    action: "graded",
    reps: num("int", "1"), interval: num("int", "1"),
    ease: num("float", 2.6), due: "2026-12-24",
  });
  // Lapse: reps reset, interval 1, ease drops by 0.8 at quality 0
  // floored at 1.3.
  assert.deepEqual(transition({
    quality: 0, year: 2026, month: 12, day: 23,
    reps: num("int", "7"), interval: num("int", "30"),
    ease: num("float", 1.4),
  }), {
    action: "graded",
    reps: num("int", "0"), interval: num("int", "1"),
    ease: num("float", 1.3), due: "2026-12-24",
  });
  // Third rep: interval = round(6 * 2.5) = 15, quality 4 keeps ease.
  assert.deepEqual(transition({
    quality: 4, year: 2026, month: 12, day: 23,
    reps: num("int", "2"), interval: num("int", "6"),
    ease: num("float", 2.5),
  }), {
    action: "graded",
    reps: num("int", "3"), interval: num("int", "15"),
    ease: num("float", 2.5), due: "2027-01-07",
  });
  // Python round is half-even: round(5 * 2.5) = round(12.5) = 12.
  const half = transition({
    quality: 4, year: 2026, month: 12, day: 23,
    reps: num("int", "3"), interval: num("int", "5"),
    ease: num("float", 2.5),
  }) as Record<string, unknown>;
  assert.deepEqual(half.interval, num("int", "12"));
});

test("transition refuses corrupt stored kinds in legacy order", () => {
  const transition = (facts: Record<string, unknown>) =>
    grade({ phase: "transition", error_source: null, ...facts });
  const base = { year: 2026, month: 12, day: 23 };
  // Lapse never reads reps/interval; ease is still read.
  assert.deepEqual(transition({
    ...base, quality: 1,
    reps: num("str", null), interval: num("str", null),
    ease: num("str", null),
  }), { action: "raise_type", op: "ease_add", kind: "str" });
  // Passing grade reads reps first.
  assert.deepEqual(transition({
    ...base, quality: 5,
    reps: num("none", null), interval: num("int", "0"),
    ease: num("float", 2.5),
  }), { action: "raise_type", op: "reps_add", kind: "none" });
  // Due overflow past 9999-12-31.
  assert.deepEqual(transition({
    quality: 5, year: 9999, month: 12, day: 31,
    reps: num("int", "0"), interval: num("int", "0"),
    ease: num("float", 2.5),
  }), { action: "raise_overflow", op: "due" });
});

test("space envelope guard and unknown method", () => {
  assert.throws(
    () => dispatchLifeStudy({
      space_id: "sp1", method: "add_card",
      params: { phase: "space", space_kind: "ok", error_source: null,
        space_id: "sp2" },
    }),
    LifeStudyCoreError,
  );
  assert.throws(
    () => dispatchLifeStudy({ space_id: "sp1", method: "nope", params: {} }),
    LifeStudyCoreError,
  );
  assert.throws(
    () => dispatchLifeStudy({ space_id: " ", method: "add_card", params: {} }),
    LifeStudyCoreError,
  );
});
