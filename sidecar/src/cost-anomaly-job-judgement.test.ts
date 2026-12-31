import assert from "node:assert/strict";
import test from "node:test";

import { dispatchCostAnomalyJob } from "./cost-anomaly-job-judgement.ts";

function call(method: string, params: Record<string, unknown> = {}) {
  return dispatchCostAnomalyJob({
    space_id: "global_legacy",
    method,
    params,
  });
}

test("aware branch judgement", () => {
  assert.deepEqual(call("aware_branch", { tzinfo_none: true }), {
    action: "replace",
  });
  assert.deepEqual(call("aware_branch", { tzinfo_none: false }), {
    action: "given",
  });
  assert.deepEqual(
    call("aware_branch", { tzinfo_error: "RuntimeError" }),
    { action: "raise", source: "tzinfo" },
  );
});

test("slot floor division and int conversion", () => {
  assert.deepEqual(
    call("slot", { timestamp: { kind: "float", value: 90000 } }),
    { action: "slot", value: "1" },
  );
  assert.deepEqual(
    call("slot", { timestamp: { kind: "float", value: -1 } }),
    { action: "slot", value: "-1" },
  );
  assert.deepEqual(
    call("slot", { timestamp: { kind: "int", value: "172800" } }),
    { action: "slot", value: "2" },
  );
  const nan = call("slot", { timestamp: { kind: "nan" } });
  assert.equal(nan.action, "raise_error");
  assert.equal(nan.error_type, "ValueError");
  const inf = call("slot", { timestamp: { kind: "inf" } });
  assert.equal(inf.action, "raise_error");
  assert.equal(inf.error_type, "ValueError");
});

test("job key and next slot step", () => {
  assert.deepEqual(
    call("job_key", { slot: { kind: "int", value: "20736" } }),
    { job_key: "jarvis.cost_anomaly.daily:20736" },
  );
  assert.deepEqual(
    call("next_slot_start", { slot: "20736" }),
    { action: "start", slot: "20737", product: 20737 * 86400 },
  );
  assert.deepEqual(
    call("next_slot_step", { slot: "20737", run_at_le_now: true }),
    { action: "increment", slot: "20738", product: 20738 * 86400 },
  );
  assert.deepEqual(
    call("next_slot_step", { slot: "20737", run_at_le_now: false }),
    { action: "done", slot: "20737" },
  );
});

test("summary and seed result judgement", () => {
  assert.deepEqual(
    call("summary", {
      anomalies_truthy: true,
      anomalies_len: 3,
      actions_truthy: false,
    }),
    {
      action: "summary",
      anomalies: 3,
      actions_source: "empty",
      audit_event: "local_scheduler.cost_anomaly.daily",
      audit_status: "success",
    },
  );
  assert.deepEqual(
    call("summary", { anomalies_truthy: false, actions_truthy: true }),
    {
      action: "summary",
      anomalies: 0,
      actions_source: "given",
      audit_event: "local_scheduler.cost_anomaly.daily",
      audit_status: "success",
    },
  );
  assert.deepEqual(
    call("seed_result", { job_id: { kind: "float", value: 42.9 } }),
    { action: "value", value: "42" },
  );
  assert.deepEqual(call("plan"), {
    job: "jarvis.cost_anomaly.daily",
    priority: "low",
    error_event: "local_scheduler.cost_anomaly.daily",
    error_status: "error",
  });
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () =>
      dispatchCostAnomalyJob({
        space_id: "global_legacy",
        method: "plan",
        params: { space_id: "other" },
      }),
    /space/i,
  );
  assert.throws(() => call("nope"), /unknown/);
});
