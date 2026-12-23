import assert from "node:assert/strict";
import test from "node:test";

import {
  CodeRunnerCoreError,
  dispatchCodeRunner,
} from "./code-runner-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchCodeRunner({
    space_id: "global_legacy",
    method: "code_runner_judgement",
    params,
  });
}

const intFact = (value: string) => ({ kind: "int", value });

test("timeout clamp: max(1, v) exact, both phases", () => {
  for (const phase of ["timeout_first", "timeout_second"]) {
    assert.deepEqual(call({ phase, value: intFact("5") }), {
      action: "clamped",
      value: "5",
    });
    assert.deepEqual(call({ phase, value: intFact("1") }), {
      action: "clamped",
      value: "1",
    });
    assert.deepEqual(call({ phase, value: intFact("0") }), {
      action: "clamped",
      value: "1",
    });
    assert.deepEqual(call({ phase, value: intFact("-30") }), {
      action: "clamped",
      value: "1",
    });
    assert.deepEqual(
      call({ phase, value: intFact("99999999999999999999999") }),
      { action: "clamped", value: "99999999999999999999999" },
    );
    assert.deepEqual(call({ phase, local: true }), { action: "local" });
    assert.deepEqual(
      call({ phase, error_source: "int_probe", value: intFact("5") }),
      { action: "raise", source: "int_probe" },
    );
  }
});

test("availability: proceed, reason form, default form", () => {
  assert.deepEqual(call({ phase: "availability", available: true }), {
    action: "proceed",
  });
  assert.deepEqual(
    call({
      phase: "availability",
      available: true,
      reason_truthy: true,
    }),
    { action: "proceed" },
  );
  assert.deepEqual(
    call({
      phase: "availability",
      available: false,
      reason_truthy: true,
    }),
    { action: "unavailable_reason" },
  );
  assert.deepEqual(
    call({
      phase: "availability",
      available: false,
      reason_truthy: false,
    }),
    { action: "unavailable_default" },
  );
  assert.deepEqual(call({ phase: "availability" }), {
    action: "unavailable_default",
  });
  assert.deepEqual(
    call({
      phase: "availability",
      available: true,
      error_source: "availability_probe",
    }),
    { action: "raise", source: "availability_probe" },
  );
});

test("outcome: success proceeds regardless of failure facts", () => {
  assert.deepEqual(call({ phase: "outcome", success: true }), {
    action: "proceed",
  });
  assert.deepEqual(
    call({
      phase: "outcome",
      success: true,
      error_truthy: true,
      rejected: true,
    }),
    { action: "proceed" },
  );
});

test("outcome: rejected prefix only for REJECTED, msg fallback form", () => {
  assert.deepEqual(
    call({
      phase: "outcome",
      success: false,
      error_truthy: true,
      rejected: true,
    }),
    { action: "rejected", msg_form: "error" },
  );
  assert.deepEqual(
    call({
      phase: "outcome",
      success: false,
      error_truthy: false,
      rejected: true,
    }),
    { action: "rejected", msg_form: "status_value" },
  );
  assert.deepEqual(
    call({
      phase: "outcome",
      success: false,
      error_truthy: true,
      rejected: false,
    }),
    { action: "failed", msg_form: "error" },
  );
  assert.deepEqual(
    call({
      phase: "outcome",
      success: false,
      error_truthy: false,
      rejected: false,
    }),
    { action: "failed", msg_form: "status_value" },
  );
  assert.deepEqual(
    call({
      phase: "outcome",
      success: false,
      error_source: "outcome_probe",
    }),
    { action: "raise", source: "outcome_probe" },
  );
});

test("result form: falsy raw unparsed, parsed, fallback raw", () => {
  assert.deepEqual(call({ phase: "result_form", raw_truthy: false }), {
    action: "raw",
  });
  assert.deepEqual(
    call({
      phase: "result_form",
      raw_truthy: false,
      parse_outcome: "parsed",
    }),
    { action: "raw" },
  );
  assert.deepEqual(
    call({
      phase: "result_form",
      raw_truthy: true,
      parse_outcome: "parsed",
    }),
    { action: "parsed" },
  );
  assert.deepEqual(
    call({
      phase: "result_form",
      raw_truthy: true,
      parse_outcome: "fallback",
    }),
    { action: "fallback_raw" },
  );
  assert.deepEqual(
    call({
      phase: "result_form",
      raw_truthy: true,
      error_source: "result_probe",
    }),
    { action: "raise", source: "result_probe" },
  );
});

test("space guard and unknown method/phase fail closed", () => {
  assert.throws(
    () =>
      dispatchCodeRunner({
        space_id: "global_legacy",
        method: "code_runner_judgement",
        params: { phase: "outcome", space_id: "other-space" },
      }),
    (error: unknown) =>
      error instanceof CodeRunnerCoreError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchCodeRunner({
        space_id: "global_legacy",
        method: "code_runner_judgement",
        params: { phase: "outcome", code_runner_space_id: "x" },
      }),
    (error: unknown) =>
      error instanceof CodeRunnerCoreError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchCodeRunner({
        space_id: "",
        method: "code_runner_judgement",
        params: { phase: "outcome" },
      }),
    (error: unknown) =>
      error instanceof CodeRunnerCoreError &&
      error.reason === "space_missing",
  );
  assert.throws(
    () => call({ phase: "nope" }),
    (error: unknown) =>
      error instanceof CodeRunnerCoreError &&
      error.reason === "bad_phase",
  );
  assert.throws(
    () =>
      dispatchCodeRunner({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    (error: unknown) =>
      error instanceof CodeRunnerCoreError &&
      error.reason === "unknown_method",
  );
});
