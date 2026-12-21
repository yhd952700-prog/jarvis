import assert from "node:assert/strict";
import test from "node:test";

import { dispatchL10kBenchmark } from "./l10k-benchmark.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchL10kBenchmark({ space_id: "global_legacy", method, params });
}

test("register checks run level -> weight -> name", () => {
  assert.deepEqual(
    call("register", { level_code: -1, weight: 0, name_present: false }),
    { valid: false, code: "unknown_level" },
  );
  assert.deepEqual(
    call("register", { level_code: 1, weight: 0, name_present: false }),
    { valid: false, code: "weight_not_positive" },
  );
  assert.deepEqual(
    call("register", { level_code: 1, weight: 1, name_present: false }),
    { valid: false, code: "name_empty" },
  );
  assert.deepEqual(
    call("register", { level_code: 4, weight: 2.5, name_present: true }),
    { valid: true, code: null },
  );
});

test("record anti-cheat order unknown -> trivial -> duplicate -> invalid", () => {
  const base = {
    known: true,
    level_code: 2,
    already_recorded: false,
    weight: 2,
    value_is_number: true,
    verified_value: 3,
  };
  assert.equal(call("record", { ...base, known: false }).reason, "unknown_task_id");
  assert.equal(
    call("record", { ...base, level_code: 0, already_recorded: true }).reason,
    "trivial_level_not_counted",
  );
  assert.equal(
    call("record", { ...base, already_recorded: true, verified_value: 0 }).reason,
    "duplicate_record_rejected",
  );
  assert.equal(
    call("record", { ...base, verified_value: 0 }).reason,
    "invalid_verified_value",
  );
  assert.deepEqual(call("record", base), {
    counted: true,
    reason: null,
    weighted_value: 6,
  });
});

test("vhl checks human minutes first, never fabricates a ratio", () => {
  assert.deepEqual(call("vhl", { verified_units: -1, human_minutes: 0 }), {
    vhl: 0,
    code: null,
  });
  assert.deepEqual(call("vhl", { verified_units: -1, human_minutes: 2 }), {
    vhl: null,
    code: "verified_units_negative",
  });
  assert.deepEqual(call("vhl", { verified_units: 10, human_minutes: 4 }), {
    vhl: 2.5,
    code: null,
  });
});

test("baseline keeps held-out isolated from headline main", () => {
  const out = call("baseline", {
    tasks: [
      { level_code: 1, weight: 1, held_out: false, fixed: true, recorded_value: 2 },
      { level_code: 1, weight: 3, held_out: true, fixed: false, recorded_value: 2 },
      { level_code: 3, weight: 1, held_out: false, fixed: true, recorded_value: null },
    ],
    total_registered: 3,
    total_recorded: 2,
    audit_count: 5,
  }) as Record<string, any>;
  assert.equal(out.fixed_task_count, 2);
  assert.equal(out.main.verified_units, 2);
  assert.equal(out.held_out.weighted_units, 6);
  assert.equal(out.levels.easy.task_count, 2);
  assert.equal(out.levels.easy.held_out_verified_units, 2);
});

test("space mismatch and unknown method refused", () => {
  assert.throws(
    () =>
      dispatchL10kBenchmark({
        space_id: "global_legacy",
        method: "vhl",
        params: { l10k_benchmark_space_id: "space-other" },
      }),
    /payload space does not match/,
  );
  assert.throws(() => call("nope", {}), /unknown l10k benchmark method/);
});
