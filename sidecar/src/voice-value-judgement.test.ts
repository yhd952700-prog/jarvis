import assert from "node:assert/strict";
import test from "node:test";
import { VoiceValueCoreError, dispatchVoiceValue }
  from "./voice-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchVoiceValue(
    { space_id: "global_legacy", method, params });
}
const v = (value: string) => ({ kind: "value", value });
const d = (value: string) => ({ kind: "digit_str", value });
const s = (value: string) => ({ kind: "str_num", value });
const bad = { kind: "invalid", value: null };

test("budget and transcribe verdicts", () => {
  const budget = (value: unknown) =>
    call("budget", { value, default: v("3000") });
  assert.deepEqual(budget(d("5000")), { value: "5000" });
  assert.deepEqual(budget(v("600000")), { value: "600000" });
  for (const b of [d("0"), d("600001"), s("5000"), v("5.5"),
      v("nan"), bad]) {
    assert.deepEqual(budget(b), { value: "3000" });
  }
  const tr = (audio: unknown, env: unknown) =>
    call("transcribe", { audio, env });
  const absent = { kind: "absent", value: null };
  assert.deepEqual(tr(v("10"), absent), { value: "4500" });
  assert.deepEqual(tr(v("10"), d("7000")), { value: "7000" });
  assert.deepEqual(tr(v("inf"), absent), { value: "2000" });
  assert.deepEqual(tr(v("1e12"), absent), { value: "600000" });
});

test("spend chars timing verdicts", () => {
  assert.deepEqual(call("spend", { value: s("1.5") }),
    { value: "1.5" });
  // round-half-even: 0.0078125 -> 0.007812, not half-up
  assert.deepEqual(call("spend", { value: v("0.0078125") }),
    { value: "0.007812" });
  for (const b of [v("-3"), v("nan"), bad]) {
    assert.deepEqual(call("spend", { value: b }), { value: "0" });
  }
  assert.deepEqual(call("chars", { value: v("33.9") }),
    { value: "33" });
  assert.deepEqual(call("chars", { value: v("1e12") }),
    { value: "10000000" });
  assert.deepEqual(call("timing", { value: v("123") }),
    { value: "123" });
  for (const b of [v("-1"), v("3600001"), v("inf"), bad]) {
    assert.deepEqual(call("timing", { value: b }),
      { value: null });
  }
});

test("bad facts and space refuse", () => {
  assert.throws(() => call("spend", { value: v("junk") }),
    VoiceValueCoreError);
  assert.throws(() => call("budget",
    { value: v("1"), default: bad }), VoiceValueCoreError);
  assert.throws(() => call("nope"), VoiceValueCoreError);
  assert.throws(() => dispatchVoiceValue(
    { space_id: "", method: "spend", params: {} }),
    VoiceValueCoreError);
  assert.throws(() => call("spend",
    { value: v("1"), space_id: "other" }),
    VoiceValueCoreError);
});
