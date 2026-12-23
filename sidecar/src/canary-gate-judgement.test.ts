import assert from "node:assert/strict";
import test from "node:test";

import {
  CanaryGateCoreError,
  dispatchCanaryGate,
} from "./canary-gate-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchCanaryGate({
    space_id: "global_legacy",
    method: "canary_gate_judgement",
    params,
  });
}

function fact(value: number): Record<string, unknown> {
  return {
    kind: Number.isInteger(value) ? "int" : "float",
    cls: "finite",
    num: String(value),
    den: "1",
  };
}

function decide(over: Record<string, unknown> = {}) {
  return {
    phase: "decide",
    error_rate: fact(1),
    max_error_rate: fact(5),
    samples: fact(500),
    min_samples: fact(100),
    get_error_source: null,
    probe_error_field: null,
    ...over,
  };
}

test("rollout gate refuses out of range, bool and other kinds", () => {
  assert.deepEqual(
    call({ phase: "rollout_gate", rollout: fact(10), error_source: null }),
    { action: "ok" },
  );
  assert.deepEqual(
    call({ phase: "rollout_gate", rollout: fact(101), error_source: null }),
    { action: "refuse", check: "rollout_pct" },
  );
  assert.deepEqual(
    call({
      phase: "rollout_gate",
      rollout: { kind: "bool", cls: null, num: null, den: null },
      error_source: null,
    }),
    { action: "refuse", check: "rollout_pct" },
  );
  assert.deepEqual(
    call({ phase: "rollout_gate", rollout: null, error_source: "rollout_get" }),
    { action: "raise", source: "rollout_get" },
  );
});

test("decide holds, rolls back, promotes in legacy order", () => {
  assert.equal(call(decide()).decision, "promote");
  assert.equal(call(decide({ samples: fact(50) })).decision, "hold");
  assert.equal(call(decide({ error_rate: fact(9) })).decision, "rollback");
  assert.equal(
    call(decide({ samples: fact(1), error_rate: fact(9) })).decision,
    "hold",
  );
  assert.equal(call(decide()).bypasses_release_gate, false);
});

test("field refusals in legacy order, get error beats refusal", () => {
  assert.deepEqual(call(decide({ error_rate: fact(-1) })), {
    action: "refuse",
    check: "error_rate",
  });
  assert.deepEqual(
    call(decide({ error_rate: fact(-1), get_error_source: "samples_get" })),
    { action: "raise", source: "samples_get" },
  );
  assert.deepEqual(
    call(decide({ min_samples: null, probe_error_field: "min_samples" })),
    { action: "raise", source: "min_samples_probe" },
  );
});

test("nan passes the >= 0 gate and never exceeds max", () => {
  const nan = { kind: "float", cls: "nan", num: null, den: null };
  assert.equal(call(decide({ error_rate: nan })).decision, "promote");
});

test("space guard and unknown method refuse", () => {
  assert.throws(
    () =>
      dispatchCanaryGate({
        space_id: "global_legacy",
        method: "canary_gate_judgement",
        params: { ...decide(), canary_gate_space_id: "other" },
      }),
    CanaryGateCoreError,
  );
  assert.throws(
    () =>
      dispatchCanaryGate({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    CanaryGateCoreError,
  );
});
