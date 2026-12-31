import assert from "node:assert/strict";
import test from "node:test";
import { LifeHouseholdCoreError, dispatchLifeHousehold }
  from "./life-household-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchLifeHousehold(
    { space_id: "s1", method: "monthly_report", params });
}

test("gate verdicts", () => {
  assert.deepEqual(call({ phase: "space", empty: true }),
    { action: "refuse_space" });
  assert.deepEqual(call({ phase: "expense", exists: false }),
    { action: "refuse_expense" });
  assert.deepEqual(call({ phase: "month", outcome: "invalid" }),
    { action: "refuse_month" });
  assert.deepEqual(call({ phase: "money", outcome: "ok",
    negative: false, zero: true, allow_zero: false }),
    { action: "refuse_money_positive" });
});

test("report selection order over", () => {
  const verdict = call({ phase: "report",
    same_space: [true, true, true, false],
    same_month: [true, true, false, true],
    spent_gt_cap: [true, false, true, true],
    account_less: [[false, false, false, false],
      [true, false, false, false],
      [false, false, false, false],
      [false, false, false, false]] });
  assert.deepEqual(verdict.order, [1, 0]);
  assert.deepEqual(verdict.over, [false, true]);
});

test("space mismatch and unknown method refuse", () => {
  assert.throws(() => dispatchLifeHousehold({
    space_id: "s1", method: "monthly_report",
    params: { phase: "space", empty: false, space_id: "s2" },
  }), LifeHouseholdCoreError);
  assert.throws(() => dispatchLifeHousehold({
    space_id: "s1", method: "nope", params: {},
  }), LifeHouseholdCoreError);
});
