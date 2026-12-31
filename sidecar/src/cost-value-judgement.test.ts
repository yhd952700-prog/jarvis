import assert from "node:assert/strict";
import test from "node:test";
import { CostValueCoreError, dispatchCostValue }
  from "./cost-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchCostValue(
    { space_id: "global_legacy", method, params });
}
const i = (value: string) =>
  ({ kind: "int", int: value, float: value });
const f = (value: string) =>
  ({ kind: "float", int: null, float: value });
const bad = { kind: "invalid", int: null, float: null };
const bool = { kind: "bool", int: null, float: null };

test("tokens timestamp total verdicts", () => {
  const tokens = (value: unknown) => call("tokens", { value });
  assert.deepEqual(tokens(i("0")), { ok: true, value: "0" });
  assert.deepEqual(tokens(i("1000000000000")),
    { ok: true, value: "1000000000000" });
  for (const b of [i("-1"), i("1000000000001"), f("1.0"),
      f("1.9"), bool, bad,
      { kind: "int", int: "overflow_pos", float: "overflow" }]) {
    assert.deepEqual(tokens(b), { ok: false, value: null });
  }
  const stamp = (value: unknown) =>
    call("timestamp", { value });
  assert.deepEqual(stamp(i("0")), { ok: true, value: "0" });
  assert.deepEqual(stamp(f("4102444800")),
    { ok: true, value: "4102444800" });
  for (const b of [f("-1"), f("4102444800.5"), f("nan"),
      f("inf"), bool, bad]) {
    assert.deepEqual(stamp(b), { ok: false, value: null });
  }
  const total = (value: unknown) => call("total", { value });
  assert.deepEqual(total(f("1.5")), { ok: true, value: "1.5" });
  assert.deepEqual(total(i("3")), { ok: true, value: "3" });
  for (const b of [f("-0.5"), f("nan"), f("inf"), bool, bad]) {
    assert.deepEqual(total(b), { ok: false, value: null });
  }
});

test("space and method guards", () => {
  assert.throws(() => dispatchCostValue(
    { space_id: "", method: "tokens", params: {} }),
    CostValueCoreError);
  assert.throws(() => call("tokens",
    { value: i("1"), cost_value_space_id: "other" }),
    CostValueCoreError);
  assert.throws(() => call("nope"), CostValueCoreError);
});
