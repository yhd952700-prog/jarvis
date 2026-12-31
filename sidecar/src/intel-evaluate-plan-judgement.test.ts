import assert from "node:assert/strict";
import test from "node:test";

import {
  IntelEvaluatePlanCoreError,
  dispatchIntelEvaluatePlan,
} from "./intel-evaluate-plan-judgement.ts";

function call(
  method: string,
  params: Record<string, unknown> = {},
) {
  return dispatchIntelEvaluatePlan({
    space_id: "s1",
    method,
    params,
  });
}

test("space and stop verdicts", () => {
  assert.deepEqual(
    call("eval_verdict", { phase: "space", space_kind: "blank" }),
    { action: "refuse_space" });
  assert.deepEqual(
    call("eval_verdict", { phase: "space", space_kind: "ok" }),
    { action: "continue" });
  assert.deepEqual(
    call("plan_validate", {
      phase: "body", method_kind: "plan",
      stop: "error", error_source: "get_probe",
    }),
    { action: "raise", source: "get_probe" });
  assert.deepEqual(
    call("conflict_scan", {
      phase: "body", method_kind: "conflict",
      stop: "refuse_record",
    }),
    { action: "refuse_record" });
});

test("eval verdict", () => {
  assert.deepEqual(
    call("eval_verdict", {
      phase: "body", method_kind: "eval", stop: null,
      passed_is_true: [false, true], dropped: 1,
      judge_state: "value", judge_score: 0.99,
    }),
    {
      action: "eval",
      verdict: "fail",
      failed_indices: [0],
      judge_score: 0.99,
      judge_is_signal_only: true,
      dropped_cross_space: 1,
    });
  const none = call("eval_verdict", {
    phase: "body", method_kind: "eval", stop: null,
    passed_is_true: [], dropped: 0,
    judge_state: "none", judge_score: null,
  });
  assert.equal(
    none.verdict, "insufficient_no_deterministic_checks");
  const pass = call("eval_verdict", {
    phase: "body", method_kind: "eval", stop: null,
    passed_is_true: [true], dropped: 0,
    judge_state: "none", judge_score: null,
  });
  assert.equal(pass.verdict, "pass");
});

test("plan verdict problems in legacy order", () => {
  assert.deepEqual(
    call("plan_validate", {
      phase: "body", method_kind: "plan", stop: null,
      sensitive_without_approval: [true, false],
      dep_known: [[true], [true, false]],
      dep_indices: [[1], [0, -1]],
      cap_usage: [9], cap_values: [5], dropped: 0,
    }),
    {
      action: "plan",
      valid: false,
      problems: [
        { kind: "sensitive", step: 0 },
        { kind: "unknown", step: 1, dep: 1 },
        { kind: "over_cap", cap: 0 },
        { kind: "cycle" },
      ],
      topological_order: [],
      dropped_cross_space: 0,
      executed: false,
    });
  const ok = call("plan_validate", {
    phase: "body", method_kind: "plan", stop: null,
    sensitive_without_approval: [false, false, false],
    dep_known: [[true], [], [true]],
    dep_indices: [[1], [], [0]],
    cap_usage: [2], cap_values: [5], dropped: 0,
  });
  assert.equal(ok.valid, true);
  assert.deepEqual(ok.topological_order, [1, 0, 2]);
});

test("clarification and conflict verdicts", () => {
  const ask = call("clarification_policy", {
    phase: "body", method_kind: "clarification", stop: null,
    missing_count: 1, risk_kind: "high",
    reversible_is_true: true, ambiguity_truthy: false,
  });
  assert.equal(
    ask.clarification_action,
    "ask_with_options_and_recommendation");
  const proceed = call("clarification_policy", {
    phase: "body", method_kind: "clarification", stop: null,
    missing_count: 1, risk_kind: "low",
    reversible_is_true: true, ambiguity_truthy: false,
  });
  assert.equal(
    proceed.clarification_action,
    "proceed_with_stated_assumption");
  assert.deepEqual(
    call("conflict_scan", {
      phase: "body", method_kind: "conflict", stop: null,
      dropped: 1,
      groups: [
        {
          key_codepoints: [98], distinct_repr_count: 2,
          updated_codepoints: [[50, 48, 50, 54], [50, 48, 50, 55]],
        },
        {
          key_codepoints: [97], distinct_repr_count: 1,
          updated_codepoints: [],
        },
      ],
    }),
    {
      action: "conflict",
      conflicts: [{ group: 0, newest_row: 1, auto_resolved: false }],
      dropped_cross_space: 1,
    });
});

test("space guard and unknown phase/method refuse", () => {
  assert.throws(
    () => dispatchIntelEvaluatePlan({
      space_id: "s1",
      method: "eval_verdict",
      params: { phase: "space", space_kind: "ok", space_id: "other" },
    }),
    IntelEvaluatePlanCoreError,
  );
  assert.throws(
    () => call("eval_verdict", { phase: "nope" }),
    IntelEvaluatePlanCoreError,
  );
  assert.throws(
    () => dispatchIntelEvaluatePlan({
      space_id: "s1", method: "nope", params: {},
    }),
    IntelEvaluatePlanCoreError,
  );
});
