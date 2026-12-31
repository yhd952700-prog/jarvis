import assert from "node:assert/strict";
import test from "node:test";

import { dispatchPlanSteps } from "./plan-steps-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchPlanSteps({
    space_id: "global_legacy", method: "validate", params,
  });
}

const step = (extra: Record<string, unknown> = {}) => ({
  is_dict: true,
  title_error: null, what_error: null,
  assignee_error: null, risk_error: null,
  title_nonempty: true, what_nonempty: true,
  assignee_match: 0, risk_match: 0,
  targets_error: null, targets_is_list: true, targets_all_str: true,
  bot_id_error: null, tool_error: null, expected_error: null,
  targets_str_error: null,
  reversible_error: null, reversible_value: true,
  rollback_error: null,
  approval_error: null, approval_value: false,
  ...extra,
});

const top = (steps: unknown[], extra: Record<string, unknown> = {}) => ({
  is_list: true, truthy_error: null, truthy: steps.length > 0,
  len_error: null, length: steps.length,
  iter_error: null, steps, ...extra,
});

test("valid steps verdict carries output booleans", () => {
  const verdict = call(top([
    step(),
    step({ assignee_match: 4, risk_match: 2,
      reversible_value: false, approval_value: true }),
  ]));
  assert.equal(verdict.error, null);
  assert.equal(verdict.code, null);
  assert.deepEqual(verdict.steps, [
    { reversible: true, approval_required: false },
    { reversible: false, approval_required: true },
  ]);
});

test("empty too-many and per-step codes in old order", () => {
  assert.equal(call(top([], { truthy: false })).code, "empty_steps");
  assert.equal(call({ is_list: false, steps: [] }).code, "empty_steps");
  assert.equal(call(top([step()], { length: 51 })).code, "too_many_steps");
  assert.equal(call(top([step({ is_dict: false })])).code, "bad_step");
  const badTitle = call(top([step({ title_nonempty: false,
    assignee_match: -1 })]));
  assert.equal(badTitle.code, "bad_step");
  assert.equal(badTitle.index, 0);
  assert.equal(call(top([step({ what_nonempty: false })])).code,
    "bad_step");
  assert.equal(call(top([step(), step({ assignee_match: -1 })])).code,
    "bad_assignee");
  assert.equal(call(top([step({ risk_match: -1 })])).code, "bad_risk");
  assert.equal(call(top([step({ targets_is_list: false })])).code,
    "bad_targets");
  assert.equal(call(top([step({ targets_all_str: false })])).code,
    "bad_targets");
});

test("conversion errors replay before checks, space guard", () => {
  const verdict = call(top([step({
    title_nonempty: false, what_error: "RuntimeError" })]));
  assert.equal(verdict.error, "RuntimeError");
  assert.equal(verdict.code, null);
  assert.equal(call(top([step({ targets_error: "KeyError",
    risk_match: -1 })])).code, "bad_risk");
  assert.equal(call(top([step({ bot_id_error: "ValueError" })])).error,
    "ValueError");
  assert.throws(() => call({ ...top([step()]), space_id: "other" }),
    /space/);
});
