import assert from "node:assert/strict";
import test from "node:test";
import { DurationValueCoreError, dispatchDurationValue }
  from "./duration-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchDurationValue(
    { space_id: "global_legacy", method, params });
}
const v = (value: string) => ({ kind: "value", value });
const span = { low: v("10.0"), high: v("900.0") };

test("bounded verdicts", () => {
  assert.deepEqual(call("bounded",
    { value: v("60.0"), ...span }), { duration: "60" });
  assert.deepEqual(call("bounded",
    { value: v("-0.0"), low: v("0.0"), high: v("900.0") }),
    { duration: "-0.0" });
  assert.deepEqual(call("bounded",
    { value: v("9.0"), ...span }), { duration: null });
  assert.deepEqual(call("bounded",
    { value: v("901.0"), ...span }), { duration: null });
  assert.deepEqual(call("bounded",
    { value: v("nan"), ...span }), { duration: null });
  assert.deepEqual(call("bounded",
    { value: v("inf"), ...span }), { duration: null });
  assert.deepEqual(call("bounded",
    { value: { kind: "bool", value: null }, ...span }),
    { duration: null });
});

test("or_default and clamped verdicts", () => {
  assert.deepEqual(call("or_default",
    { value: v("nan"), default: v("30.0"), ...span }),
    { duration: "30" });
  assert.deepEqual(call("or_default",
    { value: v("60.0"), default: v("30.0"), ...span }),
    { duration: "60" });
  assert.deepEqual(call("clamped",
    { value: v("99999.0"), default: v("30.0"), ...span }),
    { duration: "900" });
  assert.deepEqual(call("clamped",
    { value: v("-5.0"), default: v("30.0"), ...span }),
    { duration: "10" });
  assert.deepEqual(call("clamped",
    { value: v("nan"), default: v("30.0"), ...span }),
    { duration: "30" });
  assert.deepEqual(call("clamped",
    { value: v("inf"), default: v("30.0"), ...span }),
    { duration: "30" });
});

test("invalid facts and space refuse", () => {
  assert.throws(() => call("bounded",
    { value: { kind: "weird", value: null }, ...span }),
    (e: unknown) => e instanceof DurationValueCoreError &&
      e.reason === "invalid_facts");
  assert.throws(() => dispatchDurationValue(
    { space_id: "", method: "bounded", params: {} }),
    (e: unknown) => e instanceof DurationValueCoreError &&
      e.reason === "space_missing");
  assert.throws(() => call("bounded",
    { value: v("60.0"), duration_value_space_id: "other", ...span }),
    (e: unknown) => e instanceof DurationValueCoreError &&
      e.reason === "space_mismatch");
});
