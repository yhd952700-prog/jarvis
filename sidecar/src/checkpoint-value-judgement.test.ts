import assert from "node:assert/strict";
import test from "node:test";
import { CheckpointValueCoreError, dispatchCheckpointValue }
  from "./checkpoint-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchCheckpointValue(
    { space_id: "global_legacy", method, params });
}
const i = (value: string) =>
  ({ kind: "int", int: value, float: value });
const f = (value: string) =>
  ({ kind: "float", int: null, float: value });
const bad = { kind: "invalid", int: null, float: null };
const bool = { kind: "bool", int: null, float: null };
const none = { kind: "none", int: null, float: null };

test("checkpoint numeric verdicts", () => {
  assert.deepEqual(
    call("positive_int", { value: i("5"), high: i("10") }),
    { ok: true, value: "5" });
  assert.deepEqual(
    call("positive_int", { value: i("11"), high: i("10") }),
    { ok: false, value: null });
  assert.deepEqual(call("count", { value: i("7") }),
    { ok: true, value: "7" });
  assert.deepEqual(call("count", { value: f("7.0") }),
    { ok: true, value: "0" });
  assert.deepEqual(call("count_clean_zero", { value: none }),
    { ok: true, value: "1" });
  assert.deepEqual(call("count_clean_zero", { value: bool }),
    { ok: true, value: "0" });
  assert.deepEqual(call("lock_timeout", { value: f("1.5") }),
    { ok: true, value: "1.5" });
  assert.deepEqual(call("lock_timeout", { value: f("nan") }),
    { ok: false, value: null });
  assert.deepEqual(
    call("estimate", { events: i("1000000"), rate: i("2") }),
    { ok: true, value: "2" });
  assert.deepEqual(
    call("payload_numbers",
      { version: i("1"), completed: i("3"), output: i("10") }),
    { ok: true, value: "1" });
  assert.deepEqual(
    call("payload_numbers",
      { version: bool, completed: i("3"), output: i("10") }),
    { ok: false, value: null });
  assert.deepEqual(call("count", { value: bad }),
    { ok: true, value: "0" });
});

test("checkpoint space guard and unknown method", () => {
  assert.throws(
    () => dispatchCheckpointValue(
      { space_id: "", method: "count", params: {} }),
    CheckpointValueCoreError);
  assert.throws(
    () => call("count", { value: i("1"), space_id: "other" }),
    CheckpointValueCoreError);
  assert.throws(() => call("nope"), CheckpointValueCoreError);
});
