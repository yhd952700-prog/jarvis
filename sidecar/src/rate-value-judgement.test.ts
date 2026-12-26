import assert from "node:assert/strict";
import test from "node:test";
import { RateValueCoreError, dispatchRateValue }
  from "./rate-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchRateValue(
    { space_id: "global_legacy", method, params });
}
const v = (value: string) => ({ kind: "value", value });
const bad = { kind: "invalid", value: null };
const win = (value: unknown) => call("window", {
  value, low: v("0.1"), high: v("86400.0"),
  default: v("60.0") });

test("window verdicts", () => {
  assert.deepEqual(win(v("10.0")), { rate: "10" });
  assert.deepEqual(win(v("0.1")), { rate: "0.1" });
  assert.deepEqual(win(v("86400.0")), { rate: "86400" });
  for (const b of [v("nan"), v("inf"), v("-60.0"), v("0"),
      v("0.09"), v("86400.1"),
      { kind: "bool", value: null },
      { kind: "none", value: null }, bad]) {
    assert.deepEqual(win(b), { rate: "60" });
  }
});

test("sample rate verdicts", () => {
  const sr = (value: unknown) =>
    call("sample_rate", { value, default: v("16000") });
  assert.deepEqual(sr(v("44100.0")), { rate: "44100" });
  assert.deepEqual(sr(v("1000.0")), { rate: "1000" });
  assert.deepEqual(sr(v("384000.9")), { rate: "384000" });
  for (const b of [v("0"), v("-16000.0"), v("999.9"),
      v("384001.0"), v("nan"), v("inf"),
      { kind: "bool", value: null }, bad]) {
    assert.deepEqual(sr(b), { rate: "16000" });
  }
});

test("bad facts refuse", () => {
  assert.throws(() => win(v("junk")), RateValueCoreError);
  assert.throws(() => call("nope"), RateValueCoreError);
  assert.throws(() => dispatchRateValue(
    { space_id: "", method: "window", params: {} }),
    RateValueCoreError);
});
