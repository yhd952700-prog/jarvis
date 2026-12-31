import assert from "node:assert/strict";
import test from "node:test";
import { dispatchEvaluationAggregate } from "./evaluation-aggregate.ts";

const int = (v: string) => ({ t: "int", v });
const flt = (v: number | string) => ({ t: "float", v });

function call(method: string, params: Record<string, unknown>) {
  return dispatchEvaluationAggregate({
    space_id: "global_legacy", method, params,
  }) as Record<string, any>;
}

test("meteor identical tokens fragment penalty", () => {
  const out = call("meteor", {
    ref: [0, 1], hyp: [0, 1],
    alpha: flt(0.9), beta: flt(3), gamma: flt(0.5),
  });
  assert.equal(out.error, null);
  // fmean 1, penalty 0.5*(1/2)**3=0.0625
  assert.equal(out.value, "0.9375");
});

test("meteor empty and no match are zero", () => {
  assert.equal(call("meteor", {
    ref: [], hyp: [0], alpha: flt(0.9), beta: flt(3), gamma: flt(0.5),
  }).value, "0");
  assert.equal(call("meteor", {
    ref: [0], hyp: [1], alpha: flt(0.9), beta: flt(3), gamma: flt(0.5),
  }).value, "0");
});

test("cost compute total cost tps", () => {
  const out = call("cost", {
    input_tokens: int("1000"), output_tokens: int("500"),
    cost_per_1k_input: flt(2), cost_per_1k_output: flt(4),
    latency_ms: flt(1000),
  });
  assert.equal(out.error, null);
  assert.deepEqual(out.total, { t: "int", v: "1500" });
  assert.equal(out.cost, "4");
  assert.equal(out.tokens_per_second, "1500");
});

test("aggregator mean std ci summary", () => {
  const values = [int("1"), int("2"), int("3"), int("4")];
  assert.equal(call("mean", { values }).value, "2.5");
  const std = call("std_dev", { values });
  assert.equal(std.error, null);
  assert.ok(Math.abs(Number(std.value) - 1.2909944487358056) < 1e-15);
  const ci = call("confidence_interval", {
    values, confidence: flt(0.95),
  });
  assert.equal(ci.error, null);
  assert.equal(ci.degenerate, false);
  const summary = call("summary", {
    values,
    percentiles: [flt(1.75), flt(2.5), flt(3.25)],
  });
  assert.equal(summary.error, null);
  assert.equal(summary.count, 4);
  assert.equal(summary.mean, "2.5");
  assert.deepEqual(summary.min, { t: "int", v: "1" });
  assert.deepEqual(summary.max, { t: "int", v: "4" });
  assert.equal(summary.p50, "2.5");
});

test("aggregator empty summary zeros", () => {
  const out = call("summary", { values: [], percentiles: [] });
  assert.equal(out.error, null);
  assert.equal(out.count, 0);
  assert.equal(out.mean, "0");
  assert.deepEqual(out.min, { t: "float", v: "0" });
});

test("space mismatch refused", () => {
  assert.throws(
    () => dispatchEvaluationAggregate({
      space_id: "global_legacy", method: "mean",
      params: { values: [], space_id: "other" },
    }),
    /space/);
});
