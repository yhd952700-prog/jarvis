// Deductive reasoning judgement core tests
// (dual289 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  ReasoningDeductiveCoreError,
  dispatchReasoningDeductive,
} from "./reasoning-deductive-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchReasoningDeductive({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

function reason(method: string, params: Record<string, unknown>) {
  try {
    judge(method, params);
  } catch (error) {
    assert.ok(error instanceof ReasoningDeductiveCoreError);
    return (error as ReasoningDeductiveCoreError).reason;
  }
  throw new Error("expected refusal");
}

test("deduce closure firing order", () => {
  // premises [a=0]; rules b->c, a->b, a+c->d
  const verdict = judge("deduce", {
    probe_outcome: "value",
    distinct_count: 4,
    premise_ids: [0],
    rules: [
      { cond_ids: [1], conclusion_id: 2 },
      { cond_ids: [0], conclusion_id: 1 },
      { cond_ids: [0, 2], conclusion_id: 3 },
    ],
  });
  assert.equal(verdict.pick, "steps");
  assert.deepEqual(
    (verdict.steps as { rule: number }[]).map((s) => s.rule),
    [1, 0, 2],
  );
});

test("deduce known skip and empty premises fire", () => {
  const verdict = judge("deduce", {
    probe_outcome: "value",
    distinct_count: 3,
    premise_ids: [0, 1],
    rules: [
      { cond_ids: [0], conclusion_id: 1 },
      { cond_ids: [], conclusion_id: 2 },
    ],
  });
  assert.deepEqual(
    (verdict.steps as { rule: number }[]).map((s) => s.rule),
    [1],
  );
  assert.equal(judge("deduce", {
    probe_outcome: "error",
  }).pick, "raise_probe");
});

test("reason branch picks", () => {
  assert.deepEqual(judge("reason", {
    ctx_outcome: "value",
    provider_present: true,
    has_generate: true,
  }), {
    pick: "generate",
    confidence: 0.5,
    justification: "generative",
  });
  assert.equal(judge("reason", {
    ctx_outcome: "value",
    provider_present: false,
  }).pick, "fallback");
  assert.equal(judge("reason", {
    ctx_outcome: "value",
    provider_present: true,
    has_generate: false,
  }).pick, "fallback");
  assert.equal(judge("reason", {
    ctx_outcome: "error",
  }).pick, "raise_probe");
});

test("space guard and malformed facts refused", () => {
  assert.equal(reason("deduce", {
    probe_outcome: "value",
    distinct_count: 1,
    premise_ids: [1],
    rules: [],
  }), "bad_facts");
  assert.equal(reason("reason", {
    ctx_outcome: "value",
    provider_present: "yes",
  }), "bad_facts");
  assert.equal(reason("nope", {}), "unknown_method");
  assert.throws(
    () => dispatchReasoningDeductive({
      space_id: "global_legacy",
      method: "reason",
      params: {
        ctx_outcome: "value",
        provider_present: false,
        reasoning_space_id: "space-1",
      },
    }),
    (error: unknown) =>
      error instanceof ReasoningDeductiveCoreError
      && error.reason === "space_mismatch",
  );
  assert.throws(
    () => dispatchReasoningDeductive({
      method: "reason",
      params: {},
    }),
    (error: unknown) =>
      error instanceof ReasoningDeductiveCoreError
      && error.reason === "space_missing",
  );
});
