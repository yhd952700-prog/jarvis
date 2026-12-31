import assert from "node:assert/strict";
import test from "node:test";

import { dispatchCorrection } from "./correction-judgement.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchCorrection({
    space_id: "space-a", method, params,
  });
}

test("space and cap gates", () => {
  assert.deepEqual(
    call("retry_gate", { phase: "space", space_kind: "blank",
                         error_source: null }),
    { action: "refuse_space" });
  assert.deepEqual(
    call("retry_gate", { phase: "cap", cap_kind: "bool",
                         cap_negative: false, error_source: null }),
    { action: "refuse_cap_kind" });
  assert.deepEqual(
    call("retry_gate", { phase: "cap_zero", cap_zero: true,
                         error_source: null }),
    { action: "refuse_cap_positive" });
});

test("retry verdict priority", () => {
  const base = { phase: "verdict", cap: "3",
                 class_indices: [0, 0, 1], dropped: 1,
                 error_source: null };
  assert.deepEqual(
    call("retry_gate", { ...base,
      sensitive_eq: [false, true, false, false, false] }),
    { action: "verdict",
      verdict: "approval_required_no_auto_retry",
      attempts: 3, repeated_indices: [0], auto_retry: false,
      approval_required: true, dropped_cross_space: 1 });
  assert.deepEqual(
    call("retry_gate", { ...base,
      sensitive_eq: [false, false, false, false, false] }),
    { action: "verdict", verdict: "stop_max_attempts",
      attempts: 3, repeated_indices: [0], auto_retry: false,
      approval_required: false, dropped_cross_space: 1 });
  assert.equal(
    call("retry_gate", { ...base, cap: "9",
      sensitive_eq: [false, false, false, false, false] }).verdict,
    "switch_route_same_failure_twice");
  assert.equal(
    call("retry_gate", { ...base, cap: "9",
      class_indices: [0, 1],
      sensitive_eq: [false, false, false, false, false] }).verdict,
    "retry_allowed_change_one_variable");
});

test("postmortem completeness", () => {
  assert.deepEqual(
    call("postmortem_check", { phase: "changed", is_list: true,
      list_len: 2, truthy_first: true, truthy_second: true,
      error_source: null }),
    { action: "changed", multiple_variables_changed: true,
      missing_changed: false });
  assert.deepEqual(
    call("postmortem_check", { phase: "verdict",
      field_missing: [false, true, false],
      multiple_variables_changed: false,
      missing_changed: true, error_source: null }),
    { action: "verdict", complete: false,
      missing_indices: [1, 3],
      multiple_variables_changed: false });
});

test("experience conflict and list filter", () => {
  assert.deepEqual(
    call("experience_add", { phase: "conflict_row",
      space_eq: true, scope_eq: true, key_eq: true,
      text_neq: true, error_source: null }),
    { action: "conflict" });
  assert.deepEqual(
    call("experience_add", { phase: "conflict_row",
      space_eq: true, scope_eq: false, key_eq: null,
      text_neq: null, error_source: null }),
    { action: "continue" });
  assert.deepEqual(
    call("experience_list", { phase: "row", space_eq: true,
                              error_source: null }),
    { action: "include" });
  assert.throws(
    () => dispatchCorrection({
      space_id: "space-a", method: "retry_gate",
      params: { phase: "space", space_kind: "ok",
                space_id: "other", error_source: null },
    }),
    /payload space does not match/);
});
