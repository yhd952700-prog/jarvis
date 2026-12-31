import assert from "node:assert/strict";
import test from "node:test";
import { UsageValueCoreError, dispatchUsageValue }
  from "./usage-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchUsageValue(
    { space_id: "global_legacy", method, params });
}
const i = (value: string) =>
  ({ kind: "int", int: value, float: value, text: null });
const f = (value: string) =>
  ({ kind: "float", int: null, float: value, text: null });
const s = (value: string) => ({
  kind: "str", int: null, float: null,
  text: [...value].map((c) => c.codePointAt(0)),
});
const bad = { kind: "invalid", int: null, float: null,
  text: null };
const boolT = { kind: "bool", int: "1", float: null,
  text: null };
const boolF = { kind: "bool", int: "0", float: null,
  text: null };

test("usage numeric verdicts", () => {
  assert.deepEqual(
    call("cache_within_input",
      { tokens_in: i("100"), cache_read: i("80"),
        cache_write: i("50") }),
    { ok: true, value: "80,20" });
  assert.deepEqual(
    call("cache_within_input",
      { tokens_in: i("100"), cache_read: bad,
        cache_write: i("50") }),
    { ok: true, value: "0,0" });
  assert.deepEqual(call("usage_days", { value: i("30") }),
    { ok: true, value: "30" });
  assert.deepEqual(call("usage_days", { value: i("99999") }),
    { ok: true, value: "36500" });
  assert.deepEqual(call("usage_days", { value: s(" +30 ") }),
    { ok: false, value: null });
  assert.deepEqual(call("usage_days", { value: s("+30") }),
    { ok: true, value: "30" });
  assert.deepEqual(call("usage_days", { value: s("-1") }),
    { ok: false, value: null });
  assert.deepEqual(call("usage_days", { value: f("30.0") }),
    { ok: true, value: "30" });
  assert.deepEqual(call("usage_days", { value: f("30.5") }),
    { ok: false, value: null });
  assert.deepEqual(call("stored_tokens", { value: f("12.9") }),
    { ok: true, value: "12" });
  assert.deepEqual(call("stored_tokens", { value: s("12") }),
    { ok: true, value: "0" });
  assert.deepEqual(
    call("stored_tokens", { value: i("2000000000000") }),
    { ok: true, value: "1000000000000" });
  assert.deepEqual(
    call("stored_estimated", { value: boolT }),
    { ok: true, value: "1" });
  assert.deepEqual(
    call("stored_estimated", { value: boolF }),
    { ok: true, value: "0" });
  assert.deepEqual(
    call("stored_estimated", { value: i("1") }),
    { ok: true, value: "1" });
  assert.deepEqual(
    call("stored_estimated", { value: f("1.0") }),
    { ok: true, value: "0" });
});

test("usage space guard and unknown method", () => {
  assert.throws(
    () => dispatchUsageValue(
      { space_id: "", method: "stored_tokens", params: {} }),
    UsageValueCoreError);
  assert.throws(
    () => call("stored_tokens",
      { value: i("1"), space_id: "other" }),
    UsageValueCoreError);
  assert.throws(() => call("nope"), UsageValueCoreError);
});
