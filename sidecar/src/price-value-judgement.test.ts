import assert from "node:assert/strict";
import test from "node:test";
import { PriceValueCoreError, dispatchPriceValue }
  from "./price-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchPriceValue(
    { space_id: "global_legacy", method, params });
}
const v = (value: string) => ({ kind: "value", value });
const none = { kind: "none", value: null };
const fields = (over: Record<string, unknown> = {}) => ({
  pricing_kind: "dict",
  fields: {
    input_per_1m: none, input_per_1k: none,
    output_per_1m: none, output_per_1k: none,
    per_1k: none, cost_per_1k: none, ...over,
  },
});

test("token price verdicts", () => {
  assert.deepEqual(call("token", { value: v("0") }),
    { value: "0" });
  assert.deepEqual(call("token", { value: v("0.002") }),
    { value: "0.002" });
  for (const b of [v("-1"), v("inf"), v("nan"),
      { kind: "bool_true", value: null },
      { kind: "str", value: null },
      { kind: "none", value: null },
      { kind: "invalid", value: null }]) {
    assert.deepEqual(call("token", { value: b }),
      { value: null });
  }
});

test("per-1m normalisation verdicts", () => {
  assert.deepEqual(call("per_1m",
    fields({ input_per_1m: v("3"), output_per_1k: v("0.015") })),
    { value: "18" });
  // per-1m wins over per-1k in same dimension, never summed
  assert.deepEqual(call("per_1m",
    fields({ input_per_1m: v("3"), input_per_1k: v("0.003") })),
    { value: "3" });
  // invalid present key kills whole price, even unused form
  assert.deepEqual(call("per_1m",
    fields({ input_per_1m: v("3"), input_per_1k: v("-1") })),
    { value: null });
  // legacy first present wins; second ignored even if invalid
  assert.deepEqual(call("per_1m",
    fields({ per_1k: v("0.002"), cost_per_1k: v("-1") })),
    { value: "2" });
  assert.deepEqual(call("per_1m", fields()), { value: null });
  assert.deepEqual(call("per_1m",
    { pricing_kind: "invalid", fields: {} }),
    { value: null });
  // overflow total is unknown, never inf
  assert.deepEqual(call("per_1m",
    fields({ input_per_1k: v("1e308") })), { value: null });
});

test("bad facts and space refuse", () => {
  assert.throws(() => call("token", { value: v("junk") }),
    PriceValueCoreError);
  assert.throws(() => call("per_1m",
    { pricing_kind: "dict", fields: {} }),
    PriceValueCoreError);
  assert.throws(() => call("nope"), PriceValueCoreError);
  assert.throws(() => dispatchPriceValue(
    { space_id: "", method: "token", params: {} }),
    PriceValueCoreError);
  assert.throws(() => call("token",
    { value: v("1"), space_id: "other" }),
    PriceValueCoreError);
});
