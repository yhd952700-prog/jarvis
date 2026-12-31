import assert from "node:assert/strict";
import test from "node:test";

import { dispatchSystemJobs } from "./system-jobs-judgement.ts";

function call(method: string, params: Record<string, unknown> = {}) {
  return dispatchSystemJobs({
    space_id: "global_legacy",
    method,
    params,
  });
}

test("as_utc branch judgement", () => {
  assert.deepEqual(call("as_utc", { tzinfo_none: true }), {
    action: "replace",
  });
  assert.deepEqual(call("as_utc", { tzinfo_none: false }), {
    action: "astimezone",
  });
  assert.deepEqual(
    call("as_utc", { tzinfo_error: "AttributeError", tzinfo_none: true }),
    { action: "raise", source: "tzinfo" },
  );
});

test("recovery slot floor division judgement", () => {
  assert.deepEqual(
    call("slot", {
      mode: "standard",
      ts: { kind: "float", value: 1700000000.5 },
      interval: { kind: "int", value: "300" },
    }),
    { action: "slot", value: "5666666" },
  );
  assert.deepEqual(
    call("slot", {
      mode: "standard",
      ts: { kind: "float", value: -1.5 },
      interval: { kind: "int", value: "300" },
    }),
    { action: "slot", value: "-1" },
  );
  const zero = call("slot", {
    mode: "standard",
    ts: { kind: "float", value: 1 },
    interval: { kind: "int", value: "0" },
  });
  assert.equal(zero.action, "raise_error");
  assert.equal(zero.error_type, "ZeroDivisionError");
});

test("next run and daily plan judgement", () => {
  assert.deepEqual(call("daily_plan", { kind: "audit" }), {
    hour: 3,
    minute: 30,
  });
  assert.deepEqual(call("daily_plan", { kind: "redteam" }), {
    hour: 4,
    minute: 10,
  });
  assert.deepEqual(
    call("next_run", { target_le_current: true }),
    { action: "add_day" },
  );
  assert.deepEqual(
    call("next_run", { target_le_current: false }),
    { action: "return" },
  );
  assert.deepEqual(call("job_key", { kind: "recovery" }), {
    prefix: "jarvis.system.recovery_scan",
  });
});

test("next slot max derivation judgement", () => {
  assert.deepEqual(
    call("next_slot", {
      base_slot: "100",
      slot_present: true,
      own_slot: "105",
    }),
    { action: "slot", value: "106" },
  );
  assert.deepEqual(
    call("next_slot", { base_slot: "100", slot_present: false }),
    { action: "slot", value: "101" },
  );
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () =>
      dispatchSystemJobs({
        space_id: "global_legacy",
        method: "as_utc",
        params: { space_id: "other", tzinfo_none: true },
      }),
    /space/i,
  );
  assert.throws(() => call("nope"), /unknown/);
});
