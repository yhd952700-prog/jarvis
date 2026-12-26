import assert from "node:assert/strict";
import test from "node:test";
import { CallbackValueCoreError, dispatchCallbackValue }
  from "./callback-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchCallbackValue(
    { space_id: "global_legacy", method, params });
}
const v = (value: string) => ({ kind: "value", value });
const i = (value: string) => ({ kind: "int", value });

test("epoch verdicts", () => {
  assert.deepEqual(call("epoch", { value: v("1700000000.5") }),
    { value: "1700000000.5" });
  assert.deepEqual(call("epoch", { value: v("4102444800") }),
    { value: "4102444800" });
  for (const b of [v("-1"), v("4102444801"), v("inf"), v("nan"),
      { kind: "bool_true", value: null },
      { kind: "str", value: null },
      { kind: "none", value: null },
      { kind: "invalid", value: null }]) {
    assert.deepEqual(call("epoch", { value: b }), { value: "0" });
  }
});

test("status and delivered verdicts", () => {
  assert.deepEqual(call("status", { value: i("200") }),
    { value: "200" });
  assert.deepEqual(call("status", { value: i("599") }),
    { value: "599" });
  for (const b of [i("99"), i("600"), i("100000000000000000000"),
      { kind: "other", value: null }]) {
    assert.deepEqual(call("status", { value: b }), { value: null });
  }
  assert.deepEqual(call("delivered", { value: i("204") }),
    { value: "204" });
  for (const b of [i("100"), i("302"), i("404"),
      { kind: "other", value: null }]) {
    assert.deepEqual(call("delivered", { value: b }),
      { value: null });
  }
});

test("bad facts and space refuse", () => {
  assert.throws(() => call("epoch", { value: v("junk") }),
    CallbackValueCoreError);
  assert.throws(() => call("status", { value: i("20x") }),
    CallbackValueCoreError);
  assert.throws(() => call("nope"), CallbackValueCoreError);
  assert.throws(() => dispatchCallbackValue(
    { space_id: "", method: "epoch", params: {} }),
    CallbackValueCoreError);
  assert.throws(() => call("epoch",
    { value: v("1"), space_id: "other" }),
    CallbackValueCoreError);
});
