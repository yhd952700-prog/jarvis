import assert from "node:assert/strict";
import test from "node:test";
import { BudgetValueCoreError, dispatchBudgetValue }
  from "./budget-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchBudgetValue(
    { space_id: "global_legacy", method, params });
}
const i = (value: string) =>
  ({ kind: "int", int: value, float: value });
const f = (value: string) =>
  ({ kind: "float", int: null, float: value });
const s = (int: string | null, float: string | null) =>
  ({ kind: "str", int, float });
const none = { kind: "none", int: null, float: null };
const empty = { kind: "empty", int: null, float: null };
const bad = { kind: "invalid", int: null, float: null };

test("limit cost warn verdicts", () => {
  const limit = (value: unknown) =>
    call("limit_int", { value, maximum: "1000000000" });
  assert.deepEqual(limit(none), { ok: true, value: null });
  assert.deepEqual(limit(empty), { ok: true, value: null });
  assert.deepEqual(limit(i("5")), { ok: true, value: "5" });
  assert.deepEqual(limit(s("5", "5")), { ok: true, value: "5" });
  for (const b of [i("-1"), i("1000000001"), f("1.5"),
      f("nan"), s(null, "1.5"), bad]) {
    assert.deepEqual(limit(b), { ok: false, value: null });
  }
  const cost = (value: unknown) =>
    call("cost_limit", { value });
  assert.deepEqual(cost(none), { ok: true, value: null });
  // round-half-even: 0.0078125 -> 0.007812, not half-up
  assert.deepEqual(cost(f("0.0078125")),
    { ok: true, value: "0.007812" });
  for (const b of [f("-1"), f("1000000001"), f("nan"),
      f("inf"), bad]) {
    assert.deepEqual(cost(b), { ok: false, value: null });
  }
  const warn = (value: unknown) =>
    call("warn_ratio", { value });
  assert.deepEqual(warn(f("0.8")), { ok: true, value: "0.8" });
  for (const b of [f("0"), f("1"), f("nan"),
      { kind: "other", int: "0", float: "0.5" }, bad]) {
    assert.deepEqual(warn(b), { ok: false, value: null });
  }
});

test("release and stored extra verdicts", () => {
  assert.deepEqual(call("release", {
    extra_cost: i("2"), extra_calls: i("3"),
    extra_tokens: i("4"), hours: i("24"),
  }), { ok: true, extra_cost: "2", extra_calls: "3",
    extra_tokens: "4", hours: "24" });
  for (const params of [
    { extra_cost: s("5", "5"), extra_calls: i("0"),
      extra_tokens: i("0"), hours: i("24") },
    { extra_cost: i("0"), extra_calls: f("1.9"),
      extra_tokens: i("0"), hours: i("24") },
    { extra_cost: i("0"), extra_calls: i("0"),
      extra_tokens: i("0"), hours: i("24") },
    { extra_cost: i("1"), extra_calls: i("0"),
      extra_tokens: i("0"), hours: i("721") },
  ]) {
    assert.deepEqual(call("release", params), { ok: false });
  }
  assert.deepEqual(call("stored_extra", { rows: [
    { extra_cost: f("1e308"), extra_calls: i("5"),
      extra_tokens: bad },
    { extra_cost: f("-3"), extra_calls: f("2.5"),
      extra_tokens: i("7") },
  ] }), { extra_calls: "7.5", extra_tokens: "7",
    extra_cost: "1000000000" });
});

test("bad facts and space refuse", () => {
  assert.throws(() => call("cost_limit",
    { value: { kind: "float", int: null, float: "junk" } }),
    BudgetValueCoreError);
  assert.throws(() => call("nope"), BudgetValueCoreError);
  assert.throws(() => dispatchBudgetValue(
    { space_id: "", method: "cost_limit", params: {} }),
    BudgetValueCoreError);
  assert.throws(() => call("cost_limit",
    { value: i("1"), space_id: "other" }),
    BudgetValueCoreError);
});
