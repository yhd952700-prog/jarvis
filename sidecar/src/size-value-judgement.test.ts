import assert from "node:assert/strict";
import test from "node:test";
import { SizeValueCoreError, dispatchSizeValue }
  from "./size-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchSizeValue(
    { space_id: "global_legacy", method, params });
}
const v = (value: string) => ({ kind: "value", value });
const i = (value: string) => ({ kind: "int", value });
const span = { low: i("1"), high: i("10") };

test("bounded verdicts", () => {
  assert.deepEqual(call("bounded",
    { value: v("5.9"), ...span }), { size: "5" });
  assert.deepEqual(call("bounded",
    { value: v("0.5"), low: i("0"), high: i("10") }),
    { size: "0" });
  assert.deepEqual(call("bounded",
    { value: v("-0.5"), low: i("0"), high: i("10") }),
    { size: null });
  assert.deepEqual(call("bounded",
    { value: v("0.0"), ...span }), { size: null });
  assert.deepEqual(call("bounded",
    { value: v("11.0"), ...span }), { size: null });
  assert.deepEqual(call("bounded",
    { value: v("nan"), ...span }), { size: null });
  assert.deepEqual(call("bounded",
    { value: v("inf"), ...span }), { size: null });
  assert.deepEqual(call("bounded",
    { value: { kind: "bool", value: null }, ...span }),
    { size: null });
  // 2^63 double must not round into the 2^63-1 ceiling.
  assert.deepEqual(call("bounded",
    { value: v("9.223372036854776e+18"), low: i("0"),
      high: i("9223372036854775807") }), { size: null });
});

test("or_default and clamped verdicts", () => {
  assert.deepEqual(call("or_default",
    { value: v("nan"), default: i("7"), ...span }),
    { size: "7" });
  assert.deepEqual(call("or_default",
    { value: v("5.0"), default: i("7"), ...span }),
    { size: "5" });
  assert.deepEqual(call("clamped",
    { value: v("50.0"), default: i("7"), ...span }),
    { size: "10" });
  assert.deepEqual(call("clamped",
    { value: v("-5.0"), default: i("7"), ...span }),
    { size: "1" });
  assert.deepEqual(call("clamped",
    { value: v("nan"), default: i("7"), ...span }),
    { size: "7" });
  assert.deepEqual(call("clamped",
    { value: v("inf"), default: i("7"), ...span }),
    { size: "7" });
});

test("invalid facts and space refuse", () => {
  assert.throws(() => call("bounded",
    { value: { kind: "weird", value: null }, ...span }),
    (e: unknown) => e instanceof SizeValueCoreError &&
      e.reason === "invalid_facts");
  assert.throws(() => call("bounded",
    { value: v("5.0"), low: v("1.0"), high: i("10") }),
    (e: unknown) => e instanceof SizeValueCoreError &&
      e.reason === "invalid_facts");
  assert.throws(() => dispatchSizeValue(
    { space_id: "", method: "bounded", params: {} }),
    (e: unknown) => e instanceof SizeValueCoreError &&
      e.reason === "space_missing");
  assert.throws(() => call("bounded",
    { value: v("5.0"), size_value_space_id: "other", ...span }),
    (e: unknown) => e instanceof SizeValueCoreError &&
      e.reason === "space_mismatch");
});
