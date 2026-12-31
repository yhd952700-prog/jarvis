// Distill retrieval judgement core tests
// (dual291 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  AiDistillRetrievalCoreError,
  dispatchAiDistillRetrieval,
} from "./ai-distill-retrieval-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchAiDistillRetrieval({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

function reason(method: string, params: Record<string, unknown>) {
  try {
    judge(method, params);
  } catch (error) {
    assert.ok(error instanceof AiDistillRetrievalCoreError);
    return (error as AiDistillRetrievalCoreError).reason;
  }
  throw new Error("expected refusal");
}

function classifyFacts(email: boolean, briefing: boolean,
  summary: boolean) {
  return {
    email: [email, false, false, false, false, false, false],
    briefing: [briefing, false, false, false, false, false],
    summary: [summary, false, false, false, false, false, false,
      false, false, false],
  };
}

test("classify priority email over briefing over summary", () => {
  assert.equal(judge("classify", {
    classify: classifyFacts(true, true, true),
  }).category, "email_draft");
  assert.equal(judge("classify", {
    classify: classifyFacts(false, true, true),
  }).category, "briefing");
  assert.equal(judge("classify", {
    classify: classifyFacts(false, false, true),
  }).category, "summary");
  assert.equal(judge("classify", {
    classify: classifyFacts(false, false, false),
  }).category, "other");
});

test("normalize_category code label fallback", () => {
  assert.equal(judge("normalize_category", {
    value_none: false, code_index: 2, label_eq: null,
    classify: null,
  }).category, "summary");
  assert.equal(judge("normalize_category", {
    value_none: false, code_index: -1,
    label_eq: [false, true, false, false], classify: null,
  }).category, "email_draft");
  assert.equal(judge("normalize_category", {
    value_none: true, code_index: -1, label_eq: null,
    classify: classifyFacts(false, true, false),
  }).category, "briefing");
});

test("score overlap plus same-category bonus", () => {
  assert.equal(judge("score", {
    overlap: 2, category_eq: true,
  }).score, 12);
  assert.equal(judge("score", {
    overlap: 0, category_eq: false,
  }).score, 0);
});

test("retrieve scores and order ranking slice", () => {
  const scores = judge("retrieve_scores", {
    category_truthy: false,
    classify: classifyFacts(false, false, true),
    items: [
      { overlap: 1, category_eq: null,
        category_matches: [false, false, false, true] },
      { overlap: 1, category_eq: null,
        category_matches: [false, false, true, false] },
    ],
  });
  assert.equal(scores.category, "summary");
  assert.deepEqual(scores.scores, [1, 11]);
  const order = judge("retrieve_order", {
    entries: [
      { index: 0, score: 11, created_rank: 1, id_rank: 0 },
      { index: 1, score: 11, created_rank: 0, id_rank: 1 },
      { index: 2, score: 1, created_rank: 0, id_rank: 0 },
    ],
    k_int: "2",
  });
  assert.deepEqual(order.order, [1, 0]);
  assert.deepEqual(judge("retrieve_order", {
    entries: [], k_int: "-3",
  }).order, []);
});

test("build_fewshot disabled no-examples truncation over-limit", () => {
  const base = {
    category_truthy: false,
    classify: classifyFacts(false, true, false),
    header_len: 10,
  };
  assert.equal(judge("build_fewshot", {
    ...base, enabled_truthy: false, part_lens: null,
    max_chars: null,
  }).reason, "disabled");
  assert.equal(judge("build_fewshot", {
    ...base, enabled_truthy: true, part_lens: [],
    max_chars: { kind: "finite", value: 0, is_int: true },
  }).reason, "no_examples");
  const was_cut = judge("build_fewshot", {
    ...base, enabled_truthy: true, part_lens: [300, 300],
    max_chars: { kind: "finite", value: 500, is_int: true },
  });
  assert.equal(was_cut.used, true);
  assert.equal(was_cut.was_cut, true);
  assert.deepEqual(was_cut.included, [
    { index: 0, slice: null, slice_is_int: true },
  ]);
  const sliced = judge("build_fewshot", {
    ...base, enabled_truthy: true, part_lens: [900],
    max_chars: { kind: "finite", value: 500, is_int: true },
  });
  assert.deepEqual(sliced.included, [
    { index: 0, slice: 488, slice_is_int: true },
  ]);
  assert.equal(judge("build_fewshot", {
    ...base, enabled_truthy: true, part_lens: [300],
    max_chars: { kind: "finite", value: 60, is_int: true },
  }).reason, "over_limit");
});

test("fewshot_enabled default and refusals", () => {
  assert.equal(judge("fewshot_enabled", {
    settings_truthy: false, value_truthy: null,
  }).enabled, true);
  assert.equal(judge("fewshot_enabled", {
    settings_truthy: true, value_truthy: false,
  }).enabled, false);
  assert.equal(reason("nope", {}), "unknown_method");
  assert.equal(reason("score", {
    overlap: -1, category_eq: true,
  }), "bad_facts");
  assert.throws(() => dispatchAiDistillRetrieval({
    space_id: "global_legacy", method: "score",
    params: {
      overlap: 1, category_eq: true,
      distill_space_id: "other-space",
    },
  }), AiDistillRetrievalCoreError);
});
