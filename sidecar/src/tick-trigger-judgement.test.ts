import assert from "node:assert/strict";
import test from "node:test";

import { dispatchTickTrigger } from "./tick-trigger-judgement.ts";

function call(method: string, params: Record<string, unknown> = {}) {
  return dispatchTickTrigger({
    space_id: "global_legacy",
    method,
    params,
  });
}

test("interval judgement", () => {
  assert.deepEqual(
    call("interval", { value: { kind: "float", value: 2.5 } }),
    { action: "accept", interval: 2.5 },
  );
  for (const fact of [
    { kind: "float", value: 0 },
    { kind: "float", value: -1 },
    { kind: "nan" },
    { kind: "inf" },
    { kind: "neg_inf" },
  ]) {
    assert.deepEqual(call("interval", { value: fact }), {
      action: "raise_value",
    });
  }
  assert.deepEqual(call("interval", { float_error: "TypeError" }), {
    action: "raise",
    source: "float",
  });
});

test("start plan and version source", () => {
  const plan = call("start_plan", { scheduler_present: false });
  assert.equal(plan.action, "start");
  assert.deepEqual(plan.job_defaults, {
    max_instances: 1,
    coalesce: true,
    misfire_grace_time: null,
  });
  assert.equal(plan.replace_existing, true);
  assert.equal(plan.next_run, "now_utc");
  assert.deepEqual(call("start_plan", { scheduler_present: true }), {
    action: "raise_already_started",
  });
  assert.deepEqual(call("version_source", { truthy: true }), {
    source: "version",
  });
  assert.deepEqual(call("version_source", { truthy: false }), {
    source: "empty",
  });
});

test("job error classification", () => {
  assert.deepEqual(
    call("job_error", { truthy: true, is_cancelled: true }),
    { action: "ignore_cancelled" },
  );
  assert.deepEqual(
    call("job_error", { truthy: true, is_cancelled: false }),
    { action: "report" },
  );
  assert.deepEqual(
    call("job_error", { truthy: false, is_cancelled: true }),
    { action: "synthesize" },
  );
  assert.deepEqual(call("job_error", { exception_error: "RuntimeError" }), {
    action: "raise",
    source: "exception",
  });
});

test("shutdown, running and status shape", () => {
  assert.deepEqual(call("shutdown_plan", { scheduler_present: true }), {
    action: "shutdown",
  });
  assert.deepEqual(call("shutdown_plan", { scheduler_present: false }), {
    action: "noop",
  });
  assert.deepEqual(
    call("running", { scheduler_present: true, running_truthy: true }),
    { running: true },
  );
  assert.deepEqual(
    call("running", { scheduler_present: false, running_truthy: true }),
    { running: false },
  );
  const status = call("status", {
    scheduler_present: true,
    running_truthy: true,
    version_truthy: true,
    interval: 5,
    jobs: [
      { id_is_tick: false, next_run_present: true },
      { id_is_tick: true, next_run_present: true },
      { id_is_tick: true, next_run_present: false },
    ],
  });
  assert.deepEqual(status, {
    engine: "apscheduler",
    version_source: "version",
    running: true,
    interval_seconds: 5,
    job_count: 3,
    next_run_index: 1,
  });
  const empty = call("status", {
    scheduler_present: false,
    version_truthy: false,
    interval: 5,
    jobs: [],
  });
  assert.equal(empty.job_count, 0);
  assert.equal(empty.next_run_index, null);
  assert.equal(empty.running, false);
});

test("space guard and unknown method refuse", () => {
  assert.throws(
    () =>
      dispatchTickTrigger({
        space_id: "global_legacy",
        method: "interval",
        params: { space_id: "other", value: { kind: "float", value: 1 } },
      }),
    /space/,
  );
  assert.throws(() => call("nope"), /unknown tick trigger method/);
});
