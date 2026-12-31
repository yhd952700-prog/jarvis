import assert from "node:assert/strict";
import test from "node:test";

import {
  CostRoutingCoreError,
  dispatchCostRouting,
} from "./cost-routing-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchCostRouting({
    space_id: "global_legacy",
    method: "cost_routing_judgement",
    params,
  });
}

test("grade staged verdicts", () => {
  assert.deepEqual(call({ op: "grade_explicit", is_explicit: true }),
    { action: "return_pinned" });
  assert.deepEqual(call({ op: "grade_explicit", is_explicit: false }),
    { action: "probe_member" });
  assert.deepEqual(call({ op: "grade_member", is_member: true }),
    { action: "return_hard" });
  assert.deepEqual(call({ op: "grade_prev", used_tools: false }),
    { action: "probe_context" });
  assert.deepEqual(call({ op: "grade_context", is_none: true }),
    { action: "probe_estimate" });
  assert.deepEqual(call({ op: "grade_context", is_none: false }),
    { action: "probe_hard_limit" });
  assert.deepEqual(call({ op: "grade_estimate" }),
    { action: "probe_hard_limit" });
  assert.deepEqual(call({ op: "grade_hard_limit", over_hard: true }),
    { action: "return_hard" });
  assert.deepEqual(call({ op: "grade_light_limit", within_light: false }),
    { action: "return_hard" });
  assert.deepEqual(call({ op: "grade_light_result", is_light: true }),
    { action: "return_light" });
  assert.deepEqual(
    call({ op: "grade_estimate", outcome: "error",
      error_stage: "grade_estimate" }),
    { action: "raise_probe", stage: "grade_estimate" },
  );
});

test("looks_light staged verdicts", () => {
  assert.deepEqual(call({ op: "light_text", is_empty: true }),
    { action: "return_false" });
  assert.deepEqual(call({ op: "light_len", within_len: true }),
    { action: "probe_greeting" });
  assert.deepEqual(call({ op: "light_len", within_len: false }),
    { action: "probe_keyword" });
  assert.deepEqual(call({ op: "light_greeting", has_greeting: true }),
    { action: "return_true" });
  assert.deepEqual(call({ op: "light_keyword", has_keyword: false }),
    { action: "return_false" });
});

test("space guard and unknown op/method refuse", () => {
  assert.throws(
    () => dispatchCostRouting({
      space_id: "global_legacy",
      method: "cost_routing_judgement",
      params: { op: "grade_explicit", space_id: "other" },
    }),
    CostRoutingCoreError,
  );
  assert.throws(() => call({ op: "nope" }), CostRoutingCoreError);
  assert.throws(
    () => dispatchCostRouting({
      space_id: "global_legacy", method: "nope", params: {},
    }),
    CostRoutingCoreError,
  );
});
