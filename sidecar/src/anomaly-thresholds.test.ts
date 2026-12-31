import assert from "node:assert/strict";
import test from "node:test";
import { dispatchAnomalyThresholds } from "./anomaly-thresholds.ts";

const f = (v: number) => ({ t: "float", v });
const pct = (v: number) => ({ t: "value", v });

function call(method: string, params: Record<string, unknown>) {
  return dispatchAnomalyThresholds({
    space_id: "global_legacy", method, params,
  }) as Record<string, any>;
}

test("daily threshold flags over-threshold days", () => {
  const out = call("daily", {
    parts: [1, 1, 1, 1, 1, 1, 1, 10].map(f),
    p90: pct(3.7), p50: pct(1),
  });
  assert.equal(out.error, null);
  assert.equal(out.status, "ok");
  assert.equal(out.sample_days, 8);
  assert.equal(out.threshold_known_cost, "3.7");
  assert.deepEqual(out.flagged_indices, [7]);
});

test("daily insufficient sample is honest", () => {
  const out = call("daily", {
    parts: [5, 6].map(f), p90: pct(5.9), p50: pct(5.5),
  });
  assert.equal(out.status, "insufficient_sample");
  assert.equal(out.required_days, 7);
  assert.equal(out.threshold_known_cost, null);
  assert.deepEqual(out.flagged_indices, []);
});

test("cycle over p90 counted", () => {
  const out = call("cycle", {
    cycles: [24, 48, 72].map(f), p90: pct(67.2),
  });
  assert.equal(out.status, "ok");
  assert.equal(out.sample, 3);
  assert.equal(out.p90_hours, "67.2");
  assert.equal(out.over_p90_count, 1);
});

test("load threshold floors at five", () => {
  const out = call("load", {
    opens: [{ t: "int", v: 1 }, { t: "int", v: 6 }],
    p50: pct(3.5),
  });
  assert.equal(out.threshold_open, "7");
  assert.deepEqual(out.overloaded_indices, []);
});

test("space mismatch refused", () => {
  assert.throws(
    () => dispatchAnomalyThresholds({
      space_id: "global_legacy", method: "daily",
      params: { parts: [], p90: pct(0), p50: pct(0), space_id: "other" },
    }),
    /space/);
});
