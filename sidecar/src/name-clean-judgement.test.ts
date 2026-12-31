import assert from "node:assert/strict";
import test from "node:test";

import { dispatchNameClean } from "./name-clean-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchNameClean({
    space_id: "global_legacy",
    method: "name_clean_judgement",
    params,
  });
}

test("gate: empty wins, probe errors raise in old order", () => {
  assert.deepEqual(call({ phase: "gate", is_empty: true }), {
    action: "empty",
  });
  assert.deepEqual(
    call({ phase: "gate", is_empty: true, error_source: "limit_probe" }),
    { action: "empty" },
  );
  assert.deepEqual(call({ phase: "gate", error_source: "text_probe" }), {
    action: "raise",
    source: "text_probe",
  });
  assert.deepEqual(call({ phase: "gate", error_source: "empty_probe" }), {
    action: "raise",
    source: "empty_probe",
  });
  assert.deepEqual(
    call({ phase: "gate", is_empty: false, error_source: "limit_probe" }),
    { action: "raise", source: "limit_probe" },
  );
});

test("gate: length limit judgement, int and float limits", () => {
  const intLimit = (length: number, limit: string) =>
    call({
      phase: "gate",
      is_empty: false,
      length,
      limit_kind: "int",
      limit_value: limit,
    });
  assert.deepEqual(intLimit(3, "3"), { action: "proceed" });
  assert.deepEqual(intLimit(4, "3"), { action: "too_long" });
  assert.deepEqual(intLimit(1, "0"), { action: "too_long" });
  assert.deepEqual(intLimit(1, "-5"), { action: "too_long" });
  assert.deepEqual(intLimit(128, "99999999999999999999999999"), {
    action: "proceed",
  });
  const floatLimit = (length: number, limit: string) =>
    call({
      phase: "gate",
      is_empty: false,
      length,
      limit_kind: "float",
      limit_value: limit,
    });
  assert.deepEqual(floatLimit(3, "3.0"), { action: "proceed" });
  assert.deepEqual(floatLimit(3, "2.5"), { action: "too_long" });
  assert.deepEqual(floatLimit(3, "nan"), { action: "proceed" });
  assert.deepEqual(floatLimit(3, "inf"), { action: "proceed" });
  assert.deepEqual(floatLimit(3, "-inf"), { action: "too_long" });
  assert.deepEqual(
    call({ phase: "gate", is_empty: false, over_limit_fact: true }),
    { action: "too_long" },
  );
  assert.deepEqual(
    call({ phase: "gate", is_empty: false, over_limit_fact: false }),
    { action: "proceed" },
  );
});

test("control: reject gate, min codepoint, scan error precedence", () => {
  assert.deepEqual(
    call({ phase: "control", reject_control: false, min_ord: 1 }),
    { action: "ok" },
  );
  assert.deepEqual(
    call({ phase: "control", reject_control: true, min_ord: 31 }),
    { action: "control" },
  );
  assert.deepEqual(
    call({ phase: "control", reject_control: true, min_ord: 32 }),
    { action: "ok" },
  );
  assert.deepEqual(
    call({ phase: "control", reject_control: true, min_ord: null }),
    { action: "ok" },
  );
  // A control char seen before a scan error: old any() had
  // already returned True, so control wins over the error.
  assert.deepEqual(
    call({
      phase: "control",
      reject_control: true,
      min_ord: 9,
      error_source: "control_probe",
    }),
    { action: "control" },
  );
  assert.deepEqual(
    call({
      phase: "control",
      reject_control: true,
      min_ord: 65,
      error_source: "control_probe",
    }),
    { action: "raise", source: "control_probe" },
  );
  assert.deepEqual(call({ phase: "control", error_source: "reject_probe" }), {
    action: "raise",
    source: "reject_probe",
  });
});

test("space guard and unknown phase/method refuse", () => {
  assert.throws(
    () =>
      dispatchNameClean({
        space_id: "global_legacy",
        method: "name_clean_judgement",
        params: { phase: "gate", space_id: "other" },
      }),
    /space/,
  );
  assert.throws(() => call({ phase: "nope" }), /unknown name clean phase/);
  assert.throws(
    () =>
      dispatchNameClean({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    /unknown name clean method/,
  );
  assert.throws(
    () =>
      dispatchNameClean({
        space_id: "",
        method: "name_clean_judgement",
        params: {},
      }),
    /space_id is required/,
  );
});
