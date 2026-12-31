import assert from "node:assert/strict";
import test from "node:test";

import {
  HealthJudgementCoreError,
  dispatchHealthJudgement,
} from "./health-judgement.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchHealthJudgement({
    space_id: "global_legacy",
    method,
    params,
  }) as any;

test("judge: overall priority, counts, readiness, liveness", () => {
  const out = call("judge", {
    statuses: ["healthy", "unknown", "degraded"],
    process_present: true, process_status: "healthy",
  });
  assert.equal(out.overall, "degraded");
  assert.deepEqual(out.counts, {
    healthy: 1, degraded: 1, unhealthy: 0, unknown: 1,
  });
  assert.equal(out.ready, false);
  assert.deepEqual(out.unready_indices, [1, 2]);
  assert.equal(out.alive, true);
  const bad = call("judge", {
    statuses: ["degraded", "unhealthy"], process_present: true, process_status: "unhealthy",
  });
  assert.equal(bad.overall, "unhealthy");
  assert.equal(bad.alive, false);
  const empty = call("judge", { statuses: [], process_present: false, process_status: null });
  assert.equal(empty.overall, "healthy");
  assert.equal(empty.ready, true);
  assert.deepEqual(empty.unready_indices, []);
  assert.equal(empty.alive, null);
  const weird = call("judge", {
    statuses: ["bogus", null, 1], process_present: true, process_status: "bogus",
  });
  assert.equal(weird.overall, "healthy");
  assert.deepEqual(weird.counts, {
    healthy: 0, degraded: 0, unhealthy: 0, unknown: 0,
  });
  assert.equal(weird.ready, false);
  assert.deepEqual(weird.unready_indices, [0, 1, 2]);
  assert.equal(weird.alive, true);
});

test("probe: process and disk tiering incl. 0.90 boundary", () => {
  assert.equal(
    call("probe", { probe_kind: "process", ok: true }).status, "healthy");
  assert.equal(
    call("probe", { probe_kind: "process", ok: false }).status, "unknown");
  assert.equal(call("probe", {
    probe_kind: "disk", ok: true, used_fraction: 0.9,
  }).status, "degraded");
  assert.equal(call("probe", {
    probe_kind: "disk", ok: true, used_fraction: 0.8999,
  }).status, "healthy");
  assert.equal(call("probe", {
    probe_kind: "disk", ok: false, used_fraction: null,
  }).status, "unknown");
});

test("history: hours filter then Python slice semantics", () => {
  const out = call("history", {
    deltas: [10, -5, 0, 100], hours_truthy: true, limit: 2,
  });
  assert.deepEqual(out.indices, [0, 2]);
  const neg = call("history", {
    deltas: [null, null, null], hours_truthy: false, limit: -1,
  });
  assert.deepEqual(neg.indices, [0, 1]);
  const zero = call("history", {
    deltas: [null], hours_truthy: false, limit: 0,
  });
  assert.deepEqual(zero.indices, []);
});

test("space claim mismatch refused", () => {
  assert.throws(
    () => call("judge", { statuses: [], space_id: "other-space" }),
    HealthJudgementCoreError,
  );
});
