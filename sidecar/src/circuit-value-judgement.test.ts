import assert from "node:assert/strict";
import test from "node:test";
import { CircuitValueCoreError, dispatchCircuitValue }
  from "./circuit-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchCircuitValue(
    { space_id: "global_legacy", method, params });
}
const i = (value: string) =>
  ({ kind: "int", int: value, float: value });
const f = (value: string) =>
  ({ kind: "float", int: null, float: value });
const bad = { kind: "invalid", int: null, float: null };
const bool = { kind: "bool", int: null, float: null };

test("circuit numeric verdicts", () => {
  const threshold = (value: unknown) =>
    call("threshold", { value });
  assert.deepEqual(threshold(i("1")),
    { ok: true, value: "1" });
  assert.deepEqual(threshold(i("1000")),
    { ok: true, value: "1000" });
  for (const b of [i("0"), i("1001"), i("-1"), f("1.0"),
      bool, bad,
      { kind: "int", int: "overflow_pos",
        float: "overflow" }]) {
    assert.deepEqual(threshold(b),
      { ok: false, value: null });
  }
  const reset = (value: unknown) =>
    call("reset_timeout", { value });
  assert.deepEqual(reset(f("0.5")),
    { ok: true, value: "0.5" });
  assert.deepEqual(reset(i("86400")),
    { ok: true, value: "86400" });
  for (const b of [f("0"), f("-1"), f("86400.5"),
      f("nan"), f("inf"), bool, bad]) {
    assert.deepEqual(reset(b), { ok: false, value: null });
  }
  const count = (value: unknown) => call("count", { value });
  assert.deepEqual(count(i("5")), { ok: true, value: "5" });
  assert.deepEqual(count(i("2000000000000")),
    { ok: true, value: "1000000000000" });
  assert.deepEqual(count(
    { kind: "int", int: "overflow_pos", float: "overflow" }),
    { ok: true, value: "1000000000000" });
  for (const b of [i("-1"), f("1.0"), bool, bad,
      { kind: "int", int: "overflow_neg",
        float: "overflow" }]) {
    assert.deepEqual(count(b), { ok: true, value: "0" });
  }
  const restore = (value: unknown) =>
    call("restore_count", { value });
  assert.deepEqual(restore(i("0")),
    { ok: true, value: "0" });
  for (const b of [i("-1"), i("1000000000001"), f("1.0"),
      bool, bad]) {
    assert.deepEqual(restore(b),
      { ok: false, value: null });
  }
  for (const method of ["epoch", "moment"]) {
    const judge = (value: unknown) => call(method, { value });
    assert.deepEqual(judge(f("1.5")),
      { ok: true, value: "1.5" });
    assert.deepEqual(judge(i("0")),
      { ok: true, value: "0" });
    for (const b of [f("-1"), f("nan"), f("inf"), bool, bad]) {
      assert.deepEqual(judge(b),
        { ok: false, value: null });
    }
  }
});

test("space and method guards", () => {
  assert.throws(() => dispatchCircuitValue(
    { space_id: "", method: "threshold", params: {} }),
    CircuitValueCoreError);
  assert.throws(() => call("threshold",
    { value: i("1"), circuit_value_space_id: "other" }),
    CircuitValueCoreError);
  assert.throws(() => call("nope"), CircuitValueCoreError);
});
