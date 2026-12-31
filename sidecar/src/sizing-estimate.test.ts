import assert from "node:assert/strict";
import test from "node:test";

import { dispatchSizingEstimate } from "./sizing-estimate.ts";

function estimate(params: Record<string, unknown>) {
  return dispatchSizingEstimate({
    space_id: "global_legacy",
    method: "estimate",
    params,
  });
}

const base = {
  events_per_day: 1000000,
  retention_days: 365,
  avg_event_bytes: 512,
  ceiling_events_per_sec: 5000,
  safety_margin: 0.5,
};

test("projection with overhead, no bottleneck under usable ceiling", () => {
  const out = estimate(base);
  assert.equal(out.total_events, 365000000);
  assert.equal(out.storage_bytes, 365000000 * 512);
  assert.equal(out.storage_bytes_with_overhead, 365000000 * 512 * 2);
  assert.equal(out.usable_ceiling_events_per_sec, 2500);
  assert.equal(out.single_writer_bottleneck, false);
});

test("bottleneck strictly above usable ceiling, equality is not", () => {
  const over = estimate({ ...base, events_per_day: 300000000, retention_days: 30 });
  assert.equal(over.single_writer_bottleneck, true);
  const equal = estimate({
    events_per_day: 86400,
    retention_days: 1,
    avg_event_bytes: 1,
    ceiling_events_per_sec: 2,
    safety_margin: 0.5,
  });
  assert.equal(equal.sustained_events_per_sec, 1);
  assert.equal(equal.single_writer_bottleneck, false);
});

test("safety margin has no range check (old formula quirk)", () => {
  const out = estimate({ ...base, safety_margin: -0.5 });
  assert.equal(out.usable_ceiling_events_per_sec, -2500);
  assert.equal(out.single_writer_bottleneck, true);
});

test("invalid inputs fail closed with old messages", () => {
  assert.throws(
    () => estimate({ ...base, events_per_day: 0 }),
    /events_per_day\/retention_days\/avg_event_bytes must be > 0/,
  );
  assert.throws(
    () => estimate({ ...base, ceiling_events_per_sec: 0 }),
    /ceiling_events_per_sec must be > 0/,
  );
  assert.throws(
    () => estimate({ ...base, retention_days: 1.5 }),
    /retention_days must be an integer/,
  );
  assert.throws(
    () => estimate({ ...base, safety_margin: Number.NaN }),
    /safety_margin must be a finite number/,
  );
});

test("space mismatch and unknown method refused", () => {
  assert.throws(
    () =>
      dispatchSizingEstimate({
        space_id: "global_legacy",
        method: "estimate",
        params: { ...base, sizing_estimate_space_id: "space-other" },
      }),
    /payload space does not match/,
  );
  assert.throws(
    () =>
      dispatchSizingEstimate({
        space_id: "global_legacy",
        method: "nope",
        params: base,
      }),
    /unknown sizing estimate method/,
  );
});
