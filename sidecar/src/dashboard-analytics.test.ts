import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchDashboardAnalytics,
  DashboardAnalyticsCoreError,
} from "./dashboard-analytics.ts";

const fact = (value: unknown) => {
  if (value === null || value === undefined)
    return { kind: "null", value: null, truthy: false };
  if (typeof value === "boolean")
    return { kind: "bool", value, truthy: value };
  if (typeof value === "number")
    return Number.isInteger(value)
      ? { kind: "int", value: String(value), truthy: value !== 0 }
      : { kind: "float", value, truthy: value !== 0 };
  if (typeof value === "string")
    return { kind: "string", value, truthy: value.length > 0 };
  return { kind: "other", value: null, truthy: true };
};

const judge = (method: string, params: Record<string, unknown>) =>
  dispatchDashboardAnalytics({
    space_id: "global_legacy",
    method,
    params,
  }) as any;

test("clamp days converts first, then clamps 1..90", () => {
  assert.equal(judge("clamp_days", { days: fact(14) }).days, 14);
  assert.equal(judge("clamp_days", { days: fact(0) }).days, 1);
  assert.equal(judge("clamp_days", { days: fact(999) }).days, 90);
  assert.equal(judge("clamp_days", { days: fact(7.9) }).days, 7);
  assert.equal(judge("clamp_days", { days: fact("30") }).days, 30);
  assert.equal(judge("clamp_days", { days: fact(true) }).days, 1);
  assert.equal(judge("clamp_days", { days: fact("x") }).error, "ValueError");
  assert.equal(judge("clamp_days", { days: fact(null) }).error, "TypeError");
});

test("timeseries buckets: noise excluded from total, outcomes counted", () => {
  const out = judge("timeseries", {
    bucket_count: 2,
    sampled: 6,
    actual: 10,
    events: [
      { bucket: 0, event_type: "state_change", outcome: "allow" },
      { bucket: 0, event_type: "login", outcome: "allow" },
      { bucket: 0, event_type: "login", outcome: "denied" },
      { bucket: 1, event_type: "login", outcome: "other" },
      { bucket: -1, event_type: "login", outcome: "allow" },
      { bucket: 5, event_type: "state_change", outcome: "" },
    ],
  });
  assert.deepEqual(out.buckets, [
    { total: 2, allowed: 1, denied: 1, noise: 1 },
    { total: 1, allowed: 0, denied: 0, noise: 0 },
  ]);
  assert.equal(out.sampled_lt_actual, true);
  assert.equal(out.sampled_events, 6);
  assert.equal(out.actual_events, 10);
});

test("breakdown: partition, noise excluded, stable count order, quirks", () => {
  const out = judge("breakdown", {
    rows: [
      { key: "state_change:allow", count: fact(100) },
      { key: "login:allow", count: fact(3.9) },
      { key: "login:deny", count: fact("3") },
      { key: "logout", count: fact(null) },
      { key: "a:b:c", count: fact(0) },
    ],
    total_events: fact(106.7),
  });
  assert.deepEqual(out.items, [
    { type: "login", outcome: "allow", count: "3" },
    { type: "login", outcome: "deny", count: "3" },
    { type: "logout", outcome: "", count: "0" },
    { type: "a", outcome: "b:c", count: "0" },
  ]);
  assert.equal(out.excluded_noise_events, "100");
  assert.equal(out.total_events, "106");
});

test("breakdown conversion error aborts with Python error class", () => {
  const out = judge("breakdown", {
    rows: [{ key: "login:allow", count: fact("x") }],
    total_events: fact(1),
  });
  assert.equal(out.error, "ValueError");
});

test("space guard refuses mismatched payload space", () => {
  assert.throws(
    () =>
      dispatchDashboardAnalytics({
        space_id: "global_legacy",
        method: "clamp_days",
        params: { days: fact(1), space_id: "other" },
      }),
    DashboardAnalyticsCoreError,
  );
});
