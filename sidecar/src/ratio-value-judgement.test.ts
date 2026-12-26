import assert from "node:assert/strict";
import test from "node:test";
import { RatioValueCoreError, dispatchRatioValue }
  from "./ratio-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchRatioValue(
    { space_id: "global_legacy", method, params });
}
const v = (value: string) => ({ kind: "value", value });
const unit = { low: v("0.0"), high: v("1.0") };

test("bounded verdicts", () => {
  assert.deepEqual(call("bounded",
    { value: v("0.25"), ...unit }), { ratio: "0.25" });
  assert.deepEqual(call("bounded",
    { value: v("-0.0"), ...unit }), { ratio: "-0.0" });
  assert.deepEqual(call("bounded",
    { value: v("80.0"), ...unit }), { ratio: null });
  assert.deepEqual(call("bounded",
    { value: v("80.0"), low: v("0.0"), high: v("100.0") }),
    { ratio: "80" });
  assert.deepEqual(call("bounded",
    { value: v("nan"), ...unit }), { ratio: null });
  assert.deepEqual(call("bounded",
    { value: { kind: "bool", value: null }, ...unit }),
    { ratio: null });
});

test("or_default and clamped verdicts", () => {
  assert.deepEqual(call("or_default",
    { value: v("nan"), default: v("0.6"), ...unit }),
    { ratio: "0.6" });
  assert.deepEqual(call("or_default",
    { value: v("0.5"), default: v("0.6"), ...unit }),
    { ratio: "0.5" });
  assert.deepEqual(call("clamped",
    { value: v("2.0"), default: v("0.5") }), { ratio: "1" });
  assert.deepEqual(call("clamped",
    { value: v("-2.0"), default: v("0.5") }), { ratio: "0" });
  assert.deepEqual(call("clamped",
    { value: v("nan"), default: v("0.5") }), { ratio: "0.5" });
});

test("invalid facts and space refuse", () => {
  assert.throws(() => call("bounded",
    { value: { kind: "weird", value: null }, ...unit }),
    (e: unknown) => e instanceof RatioValueCoreError &&
      e.reason === "invalid_facts");
  assert.throws(() => dispatchRatioValue(
    { space_id: "", method: "bounded", params: {} }),
    (e: unknown) => e instanceof RatioValueCoreError &&
      e.reason === "space_missing");
  assert.throws(() => call("bounded",
    { value: v("0.5"), ratio_value_space_id: "other", ...unit }),
    (e: unknown) => e instanceof RatioValueCoreError &&
      e.reason === "space_mismatch");
});
