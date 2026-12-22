import assert from "node:assert/strict";
import test from "node:test";

import { dispatchIntelWeekly } from "./intel-weekly-judgement.ts";

function call(method: string, params: Record<string, unknown> = {}) {
  return dispatchIntelWeekly({
    space_id: "global_legacy",
    method,
    params,
  });
}

test("next weekly run judgement", () => {
  assert.deepEqual(call("next_run"), { days: 7 });
});

test("weekly job key ISO judgement", () => {
  assert.deepEqual(
    call("job_key", {
      year: { kind: "int", value: "2026" },
      week: { kind: "int", value: "46" },
    }),
    { job_key: "jarvis.intel.weekly_scan:2026-W46" },
  );
  assert.deepEqual(
    call("job_key", {
      year: { kind: "int", value: "2027" },
      week: { kind: "int", value: "1" },
    }),
    { job_key: "jarvis.intel.weekly_scan:2027-W01" },
  );
  assert.deepEqual(
    call("job_key", {
      iso_error: "AttributeError",
      year: { kind: "int", value: "2026" },
      week: { kind: "int", value: "46" },
    }),
    { action: "raise", source: "iso" },
  );
  const floatWeek = call("job_key", {
    year: { kind: "int", value: "2026" },
    week: { kind: "float", value: 46 },
  });
  assert.equal(floatWeek.action, "raise_error");
  assert.equal(floatWeek.error_type, "ValueError");
});

test("now source and scheduler now judgement", () => {
  assert.deepEqual(call("now_source", { now_truthy: true }), {
    action: "given",
  });
  assert.deepEqual(call("now_source", { now_truthy: false }), {
    action: "clock",
  });
  assert.deepEqual(
    call("now_source", { bool_error: "RuntimeError", now_truthy: true }),
    { action: "raise", source: "bool" },
  );
  assert.deepEqual(call("scheduler_now", { now_fn_callable: true }), {
    action: "call",
  });
  assert.deepEqual(call("scheduler_now", { now_fn_callable: false }), {
    action: "utc",
  });
});

test("allow network judgement", () => {
  assert.deepEqual(call("allow_network", { explicit_present: true }), {
    action: "explicit",
  });
  for (const value of ["1", "true", "yes", "on"]) {
    assert.deepEqual(
      call("allow_network", {
        explicit_present: false,
        env_normalized: value,
      }),
      { action: "env", allow: true },
    );
  }
  for (const value of ["", "0", "false", "off", "enabled"]) {
    assert.deepEqual(
      call("allow_network", {
        explicit_present: false,
        env_normalized: value,
      }),
      { action: "env", allow: false },
    );
  }
});

test("report stamp and summary branch judgement", () => {
  assert.deepEqual(
    call("report_stamp", {
      report_dir_truthy: true,
      timestamp: "2026-11-06T03:00:00",
    }),
    { action: "path", filename: "osi-weekly-20261106T030000.md" },
  );
  assert.deepEqual(call("report_stamp", { report_dir_truthy: false }), {
    action: "none",
  });
  assert.deepEqual(call("summary_branch", { tracked_count: 0 }), {
    action: "skipped",
    patch: {
      skipped: "no_tracked_repos",
      repos_requested: 0,
      repos_reserved: 0,
      tokens_used: 0,
      report_path: null,
    },
  });
  assert.deepEqual(call("summary_branch", { tracked_count: 3 }), {
    action: "scan",
  });
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () =>
      dispatchIntelWeekly({
        space_id: "global_legacy",
        method: "next_run",
        params: { space_id: "other" },
      }),
    /space/i,
  );
  assert.throws(() => call("nope"), /unknown/);
});
