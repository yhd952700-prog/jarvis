import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchBackendDStatus,
  BackendDStatusCoreError,
} from "./backend-d-status.ts";

const call = (params: Record<string, unknown>) =>
  dispatchBackendDStatus({
    space_id: "global_legacy",
    method: "status",
    params,
  });

const base = () => ({
  document_generation: { present: [true, true, true, true] },
  voice: { ready: [true, true, false] },
  retention_deletion: {
    enabled: false,
    category_values: [30, 0, 7, 0],
  },
  cost_anomaly: {
    alerting: 0,
    total: 0,
    anomalies: 0,
    unknown: 0,
    scan_tier: "not_configured",
    scan_bots: 0,
  },
  chaos_drill: { has_last: false, passed: 0, total: 0 },
});

test("five-item tiers, counts and detail codes", () => {
  const out = call(base()) as any;
  const byId = Object.fromEntries(out.items.map((i: any) => [i.id, i]));
  assert.equal(byId.document_generation.tier, "ready");
  assert.equal(byId.document_generation.count, 4);
  assert.equal(byId.voice.tier, "degraded");
  assert.equal(byId.voice.count, 2);
  assert.equal(byId.retention_deletion.tier, "not_configured");
  assert.equal(byId.retention_deletion.count, 2);
  assert.equal(byId.cost_anomaly.tier, "not_configured");
  assert.equal(byId.chaos_drill.tier, "not_run");
  assert.deepEqual(out.counts, {
    total: 5,
    ready: 1,
    degraded: 1,
    unavailable: 0,
    not_configured: 2,
    not_run: 1,
    error: 0,
  });
});

test("degraded and error branches", () => {
  const p: any = base();
  p.document_generation = { present: [false, false, false, false] };
  p.voice = { probe_error: true };
  p.retention_deletion = { enabled: true, category_values: [1, 1, 1, 1] };
  p.cost_anomaly = {
    alerting: 1,
    total: 2,
    anomalies: 1,
    unknown: 3,
    scan_tier: "degraded",
    scan_bots: 2,
  };
  p.chaos_drill = { has_last: true, passed: 3, total: 4 };
  const out = call(p) as any;
  const byId = Object.fromEntries(out.items.map((i: any) => [i.id, i]));
  assert.equal(byId.document_generation.tier, "unavailable");
  assert.equal(byId.voice.tier, "error");
  assert.equal(byId.voice.count, null);
  assert.equal(byId.retention_deletion.tier, "ready");
  assert.equal(byId.cost_anomaly.tier, "degraded");
  assert.equal(byId.cost_anomaly.count, 2);
  assert.deepEqual(byId.cost_anomaly.parts, [
    "balance",
    "anomalies",
    "unknown",
  ]);
  assert.equal(byId.chaos_drill.tier, "degraded");
  assert.equal(byId.chaos_drill.count_label, "/4 项通过");
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () =>
      dispatchBackendDStatus({
        space_id: "global_legacy",
        method: "status",
        params: { space_id: "other" },
      }),
    BackendDStatusCoreError,
  );
  assert.throws(
    () =>
      dispatchBackendDStatus({
        space_id: "",
        method: "status",
        params: {},
      }),
    BackendDStatusCoreError,
  );
  assert.throws(
    () =>
      dispatchBackendDStatus({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    BackendDStatusCoreError,
  );
});
