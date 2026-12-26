import assert from "node:assert/strict";
import test from "node:test";
import { SpeechValueCoreError, dispatchSpeechValue }
  from "./speech-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchSpeechValue(
    { space_id: "global_legacy", method, params });
}
const v = (value: string) => ({ kind: "value", value });
const i = (value: string) => ({ kind: "int", value });
const bad = { kind: "invalid", value: null };

test("segment bounds verdicts", () => {
  assert.deepEqual(call("segment",
    { start: i("0"), end: v("1.5") }),
    { value: ["0", "1.5"] });
  for (const [start, end] of [[v("nan"), v("1")],
      [v("0"), v("inf")], [v("-1"), v("1")],
      [v("2"), v("1")], [bad, v("1")]]) {
    assert.deepEqual(call("segment", { start, end }),
      { value: null });
  }
});

test("chunk and setting verdicts", () => {
  assert.deepEqual(call("chunk", { value: v("0.5") }),
    { value: "0.5" });
  for (const b of [v("nan"), v("0"), v("10.5"), bad]) {
    assert.deepEqual(call("chunk", { value: b }),
      { value: "0.1" });
  }
  const setting = (value_ms: unknown) => call("setting", {
    value_ms, default_ms: i("300"),
    low_ms: i("0"), high_ms: i("1000") });
  assert.deepEqual(setting(i("250")), { value: "0.25" });
  assert.deepEqual(setting(i("5000")), { value: "1" });
  assert.deepEqual(setting(v("nan")), { value: "0.3" });
  assert.deepEqual(setting(bad), { value: "0.3" });
});

test("speaker count verdicts", () => {
  assert.deepEqual(call("speakers", { value: i("-1") }),
    { value: "-1" });
  assert.deepEqual(call("speakers", { value: i("64") }),
    { value: "64" });
  for (const b of [i("0"), i("65"), v("2"),
      { kind: "bool_true", value: null }, bad]) {
    assert.deepEqual(call("speakers", { value: b }),
      { value: null });
  }
});

test("bad facts and space refuse", () => {
  assert.throws(() => call("chunk", { value: v("junk") }),
    SpeechValueCoreError);
  assert.throws(() => call("setting", {
    value_ms: i("1"), default_ms: bad,
    low_ms: i("0"), high_ms: i("1") }),
    SpeechValueCoreError);
  assert.throws(() => call("nope"), SpeechValueCoreError);
  assert.throws(() => dispatchSpeechValue(
    { space_id: "", method: "chunk", params: {} }),
    SpeechValueCoreError);
  assert.throws(() => call("chunk",
    { value: v("1"), space_id: "other" }),
    SpeechValueCoreError);
});
