import assert from "node:assert/strict";
import test from "node:test";
import { CountValueCoreError, dispatchCountValue }
  from "./count-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchCountValue(
    { space_id: "global_legacy", method, params });
}
const v = (value: string) => ({ kind: "value", value });
const i = (value: string) => ({ kind: "int", value });
const d = { default: i("7") };

test("nonneg verdicts", () => {
  assert.deepEqual(call("nonneg_int",
    { value: v("5.9"), ...d }), { count: "5" });
  assert.deepEqual(call("nonneg_int",
    { value: v("0.0"), ...d }), { count: "0" });
  assert.deepEqual(call("nonneg_int",
    { value: v("-0.0"), ...d }), { count: "0" });
  // Negative counts land on the default, never clamp to 0.
  assert.deepEqual(call("nonneg_int",
    { value: v("-0.5"), ...d }), { count: "7" });
  assert.deepEqual(call("nonneg_int",
    { value: v("-1.0"), ...d }), { count: "7" });
  assert.deepEqual(call("nonneg_int",
    { value: v("nan"), ...d }), { count: "7" });
  assert.deepEqual(call("nonneg_int",
    { value: v("inf"), ...d }), { count: "7" });
  assert.deepEqual(call("nonneg_int",
    { value: { kind: "bool", value: null }, ...d }),
    { count: "7" });
  assert.deepEqual(call("nonneg_int",
    { value: { kind: "none", value: null }, ...d }),
    { count: "7" });
  // Above the ceiling clamps to 2^63-1 exactly.
  assert.deepEqual(call("nonneg_int",
    { value: v("9.223372036854776e+18"), ...d }),
    { count: "9223372036854775807" });
  assert.deepEqual(call("nonneg_int",
    { value: v("1e+30"), ...d }),
    { count: "9223372036854775807" });
});

test("refusals", () => {
  assert.throws(() => call("bounded",
    { value: v("1.0"), ...d }), CountValueCoreError);
  assert.throws(() => dispatchCountValue(
    { space_id: "", method: "nonneg_int",
      params: { value: v("1.0"), ...d } }),
    CountValueCoreError);
  assert.throws(() => call("nonneg_int",
    { value: v("1.0"), default: i("x") }),
    CountValueCoreError);
  assert.throws(() => call("nonneg_int",
    { value: { kind: "bogus", value: null }, ...d }),
    CountValueCoreError);
});
