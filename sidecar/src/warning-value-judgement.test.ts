import assert from "node:assert/strict";
import test from "node:test";
import { WarningValueCoreError, dispatchWarningValue }
  from "./warning-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchWarningValue(
    { space_id: "global_legacy", method, params });
}
const v = (value: string) => ({ kind: "value", value });

test("enum verdicts", () => {
  assert.deepEqual(call("severity", { name: " high " }),
    { name: "HIGH" });
  assert.deepEqual(call("state", { name: "ﬁring" }),
    { name: "FIRING" });
  assert.deepEqual(call("state", { name: "suppreßed" }),
    { name: "SUPPRESSED" });
  assert.deepEqual(call("type", { name: "metric_threshold" }),
    { name: "METRIC_THRESHOLD" });
  assert.deepEqual(call("type", { name: "CUSTOM" }),
    { name: "CUSTOM" });
  for (const b of ["junk", "", null, "﻿HIGH"]) {
    assert.deepEqual(call("severity", { name: b }),
      { name: null });
  }
});

test("epoch and finite verdicts", () => {
  assert.deepEqual(call("epoch", { value: v("1700000000.5") }),
    { value: "1700000000.5" });
  assert.deepEqual(call("epoch", { value: v("0") }),
    { value: "0" });
  for (const b of [v("-1"), v("inf"), v("nan"),
      { kind: "bool_true", value: null },
      { kind: "str", value: null },
      { kind: "none", value: null },
      { kind: "invalid", value: null }]) {
    assert.deepEqual(call("epoch", { value: b }),
      { value: null });
  }
  assert.deepEqual(call("finite", { value: v("-2.5") }),
    { value: "-2.5" });
  assert.deepEqual(
    call("finite", { value: { kind: "bool_true", value: null } }),
    { value: "1" });
  assert.deepEqual(
    call("finite", { value: { kind: "bool_false", value: null } }),
    { value: "0" });
  for (const b of [v("inf"), v("nan"),
      { kind: "str", value: null }]) {
    assert.deepEqual(call("finite", { value: b }),
      { value: null });
  }
});

test("count verdicts", () => {
  const c = (value: unknown) =>
    call("count", { value, low: "1", high: "1000" });
  assert.deepEqual(c({ kind: "int", value: "3" }),
    { value: "3" });
  assert.deepEqual(c({ kind: "int", value: "1000" }),
    { value: "1000" });
  for (const b of [{ kind: "int", value: "0" },
      { kind: "int", value: "1001" },
      { kind: "int", value: "-5" },
      { kind: "other", value: null }]) {
    assert.deepEqual(c(b), { value: null });
  }
});

test("bad facts refuse", () => {
  assert.throws(
    () => call("epoch", { value: v("junk") }),
    WarningValueCoreError);
  assert.throws(() => call("nope"), WarningValueCoreError);
  assert.throws(() => dispatchWarningValue(
    { space_id: "", method: "epoch", params: {} }),
    WarningValueCoreError);
});
