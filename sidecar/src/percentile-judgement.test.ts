import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchPercentile,
} from "./percentile-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchPercentile({
    space_id: "global_legacy", method: "percentile", params,
  });
}

test("method whitelist gate", () => {
  assert.deepEqual(
    call({ phase: "method", label_by_value: "linear",
           label_by_hash: "linear", eq_claim: null }),
    { action: "continue", method: "linear" });
  assert.deepEqual(
    call({ phase: "method", label_by_value: null,
           label_by_hash: null, eq_claim: null }),
    { action: "raise_method" });
  assert.deepEqual(
    call({ phase: "method", label_by_value: "linear",
           label_by_hash: "higher", eq_claim: false }),
    { action: "raise_method" });
  assert.deepEqual(
    call({ phase: "method", label_by_value: null,
           label_by_hash: "nearest", eq_claim: true }),
    { action: "continue", method: "nearest" });
  assert.deepEqual(
    call({ phase: "method", label_by_value: null,
           label_by_hash: null, eq_claim: null,
           error_source: "method_probe" }),
    { action: "raise", source: "method_probe" });
});

test("percent finite range gate", () => {
  const base = { phase: "percent", kind: "float",
    float_error: null, finite: true,
    below_zero: false, above_hundred: false };
  assert.deepEqual(call(base), { action: "continue" });
  assert.deepEqual(
    call({ ...base, kind: "bool" }),
    { action: "raise_percent_kind" });
  assert.deepEqual(
    call({ ...base, float_error: "overflow", finite: null }),
    { action: "raise_percent_overflow" });
  assert.deepEqual(
    call({ ...base, finite: false }),
    { action: "raise_percent_nonfinite" });
  assert.deepEqual(
    call({ ...base, above_hundred: true }),
    { action: "raise_percent_range" });
});

test("values, iter and sample gates", () => {
  assert.deepEqual(
    call({ phase: "values", kind: "other" }),
    { action: "continue" });
  for (const kind of ["none", "str", "bytes", "dict"]) {
    assert.deepEqual(
      call({ phase: "values", kind }),
      { action: "raise_not_sequence" });
  }
  assert.deepEqual(
    call({ phase: "iter", outcome: "type_error" }),
    { action: "raise_not_sequence" });
  assert.deepEqual(
    call({ phase: "iter", outcome: "done" }),
    { action: "continue" });
  const sample = { phase: "sample", kind: "int",
    float_error: null, finite: true,
    below_zero: false, above_hundred: false };
  assert.deepEqual(call(sample), { action: "continue" });
  assert.deepEqual(
    call({ ...sample, kind: "other" }),
    { action: "raise_sample_kind" });
  assert.deepEqual(
    call({ ...sample, float_error: "type_error",
           finite: null }),
    { action: "raise_not_sequence" });
  assert.deepEqual(
    call({ ...sample, finite: false }),
    { action: "raise_sample_nonfinite" });
});

test("plan, result and space guard fail closed", () => {
  assert.deepEqual(
    call({ phase: "plan", count: 0 }),
    { action: "return_zero" });
  assert.deepEqual(
    call({ phase: "plan", count: 3 }),
    { action: "compute", count: 3 });
  assert.deepEqual(
    call({ phase: "result", finite: false }),
    { action: "raise_result_nonfinite" });
  assert.throws(
    () => dispatchPercentile({
      space_id: "global_legacy", method: "percentile",
      params: { phase: "plan", space_id: "space-b" },
    }), /does not match/);
  assert.throws(
    () => call({ phase: "nope" }),
    /unknown percentile phase/);
});
