import assert from "node:assert/strict";
import test from "node:test";
import { MoneyAmountCoreError, dispatchMoneyAmount }
  from "./money-amount-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchMoneyAmount(
    { space_id: "global_legacy", method, params });
}
const v = (value: string) => ({ kind: "value", value });

test("finite nonnegative verdicts", () => {
  assert.deepEqual(call("finite_nonnegative",
    { value: v("0.0") }), { amount: "0" });
  assert.deepEqual(call("finite_nonnegative",
    { value: v("-0.0") }), { amount: "-0.0" });
  assert.deepEqual(call("finite_nonnegative",
    { value: v("1.5") }), { amount: "1.5" });
  assert.deepEqual(call("finite_nonnegative",
    { value: v("-1.0") }), { amount: null });
  assert.deepEqual(call("finite_nonnegative",
    { value: v("inf") }), { amount: null });
  assert.deepEqual(call("finite_nonnegative",
    { value: v("nan") }), { amount: null });
  assert.deepEqual(call("finite_nonnegative",
    { value: { kind: "bool", value: null } }),
    { amount: null });
  assert.deepEqual(call("finite_nonnegative",
    { value: { kind: "none", value: null } }),
    { amount: null });
  assert.deepEqual(call("finite_nonnegative",
    { value: { kind: "invalid", value: null } }),
    { amount: null });
});

test("finite positive verdicts", () => {
  assert.deepEqual(call("finite_positive",
    { value: v("0.0") }), { amount: null });
  assert.deepEqual(call("finite_positive",
    { value: v("-0.0") }), { amount: null });
  assert.deepEqual(call("finite_positive",
    { value: v("0.01") }), { amount: "0.01" });
});

test("invalid facts and space refuse", () => {
  assert.throws(() => call("finite_nonnegative",
    { value: { kind: "weird", value: null } }),
    (e: unknown) => e instanceof MoneyAmountCoreError &&
      e.reason === "invalid_facts");
  assert.throws(() => dispatchMoneyAmount(
    { space_id: "", method: "finite_nonnegative",
      params: {} }),
    (e: unknown) => e instanceof MoneyAmountCoreError &&
      e.reason === "space_missing");
  assert.throws(() => call("finite_nonnegative",
    { value: v("1.0"), money_amount_space_id: "other" }),
    (e: unknown) => e instanceof MoneyAmountCoreError &&
      e.reason === "space_mismatch");
});
