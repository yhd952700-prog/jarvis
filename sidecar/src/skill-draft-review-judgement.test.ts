import assert from "node:assert/strict";
import test from "node:test";

import { dispatchSkillDraftReview } from "./skill-draft-review-judgement.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchSkillDraftReview({
    space_id: "global_legacy", method, params,
  });
}

test("goal gate and replay order", () => {
  assert.deepEqual(call("goal", {
    is_dict: true,
    state: { conv_ref: null, eq: [false, false] },
  }), { outcome: "none" });
  assert.deepEqual(call("goal", {
    is_dict: true,
    state: { conv_ref: 4, eq: [true, false] },
  }), { outcome: "replay", ref: 4 });
});

test("team failure skip and clip take", () => {
  assert.deepEqual(call("team_failure", {
    error: { conv_ref: null, length: 0 },
    title: { conv_ref: null, present: true },
  }), { outcome: "skip" });
  const verdict = call("team_failure", {
    error: { conv_ref: null, length: 500 },
    title: { conv_ref: null, present: false },
  }) as { outcome: string; take: number };
  assert.equal(verdict.outcome, "review");
  assert.equal(verdict.take, 400);
});

test("space mismatch refused", () => {
  assert.throws(
    () => call("goal", { space_id: "other", is_dict: false }),
    /space/);
});
