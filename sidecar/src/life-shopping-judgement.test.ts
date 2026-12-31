import assert from "node:assert/strict";
import test from "node:test";
import { LifeShoppingCoreError, dispatchLifeShopping }
  from "./life-shopping-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchLifeShopping(
    { space_id: "s1", method: "compare", params });
}

test("gate verdicts", () => {
  assert.deepEqual(call({ phase: "space", empty: true }),
    { action: "refuse_space" });
  assert.deepEqual(
    call({ phase: "qty", outcome: "invalid", below_one: false }),
    { action: "refuse_qty_invalid" });
  assert.deepEqual(
    call({ phase: "qty", outcome: "ok", below_one: true }),
    { action: "refuse_qty_min" });
  assert.deepEqual(call({ phase: "money", outcome: "ok",
    negative: false, zero: true, allow_zero: false }),
    { action: "refuse_money_positive" });
  assert.deepEqual(call({ phase: "currency",
    length_ok: true, alpha: false }),
    { action: "refuse_currency" });
  assert.deepEqual(call({ phase: "day", outcome: "invalid" }),
    { action: "refuse_day" });
});

test("compare selection ranking stale", () => {
  const verdict = call({ phase: "compare",
    same_space: [true, true, true, false],
    same_item: [true, true, true, true],
    same_currency: [true, true, false, true],
    age_days: [40, 1, null, null],
    unit_less: [[false, false, false, false],
      [true, false, false, false],
      [false, false, false, false],
      [false, false, false, false]] });
  assert.deepEqual(verdict.order, [1, 0]);
  assert.deepEqual(verdict.stale, [false, true]);
  assert.equal(verdict.excluded_other_currency, 1);
  assert.equal(verdict.cheapest_index, 1);
  assert.equal(verdict.order_placed, false);
});

test("space mismatch and unknown method refuse", () => {
  assert.throws(() => dispatchLifeShopping({
    space_id: "s1", method: "compare",
    params: { phase: "space", empty: false, space_id: "s2" },
  }), LifeShoppingCoreError);
  assert.throws(() => dispatchLifeShopping({
    space_id: "s1", method: "nope", params: {},
  }), LifeShoppingCoreError);
});
