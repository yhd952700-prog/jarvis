import assert from "node:assert/strict";
import test from "node:test";

import { dispatchEvaluationMetrics } from "./evaluation-metrics.ts";

function call(method: string, params: Record<string, unknown> = {}) {
  return dispatchEvaluationMetrics({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

test("pass_at_k judgement incl. zero contracts", () => {
  assert.equal(call("pass_at_k", { num_samples: 10, num_correct: 0, k: 1 }).value, 0);
  assert.equal(call("pass_at_k", { num_samples: 10, num_correct: 10, k: 1 }).value, 1);
  assert.equal(call("pass_at_k", { num_samples: 10, num_correct: 3, k: 10 }).value, 1);
  const v = call("pass_at_k", { num_samples: 10, num_correct: 3, k: 5 }).value as number;
  assert.ok(Math.abs(v - (1 - (7 * 6 * 5 * 4 * 3) / (10 * 9 * 8 * 7 * 6))) < 1e-15);
  assert.equal(call("pass_at_k", { num_samples: 10, num_correct: 3, k: -2 }).value, 0);
});

test("accuracy over encoded label codes", () => {
  assert.equal(call("accuracy", { y_true: [0, 1, 1], y_pred: [0, 0, 1] }).value, 2 / 3);
  assert.equal(call("accuracy", { y_true: [0], y_pred: [0, 1] }).value, 0);
  assert.equal(call("accuracy", { y_true: [], y_pred: [] }).value, 0);
});

test("precision_recall_f1 binary/macro/micro/weighted/other", () => {
  const binary = call("precision_recall_f1", {
    y_true: [1, 1, 0, 0],
    y_pred: [1, 0, 1, 0],
    positive_label: 1,
    average: "binary",
  });
  assert.deepEqual(binary, { precision: 0.5, recall: 0.5, f1: 0.5 });
  const macro = call("precision_recall_f1", {
    y_true: [0, 1, 2, 2],
    y_pred: [0, 1, 2, 1],
    positive_label: 1,
    average: "macro",
  });
  assert.ok(Math.abs((macro.f1 as number) - (1 + 2 / 3 + 2 / 3) / 3) < 1e-15);
  const micro = call("precision_recall_f1", {
    y_true: [0, 1, 2],
    y_pred: [0, 1, 1],
    positive_label: 1,
    average: "micro",
  });
  assert.deepEqual(micro, { precision: 2 / 3, recall: 2 / 3, f1: 2 / 3 });
  // Unknown average falls into the weighted branch, as before.
  const other = call("precision_recall_f1", {
    y_true: [0, 1, 1],
    y_pred: [0, 1, 0],
    positive_label: 1,
    average: "other",
  });
  const weighted = call("precision_recall_f1", {
    y_true: [0, 1, 1],
    y_pred: [0, 1, 0],
    positive_label: 1,
    average: "weighted",
  });
  assert.deepEqual(other, weighted);
  assert.deepEqual(
    call("precision_recall_f1", {
      y_true: [],
      y_pred: [],
      positive_label: 1,
      average: "binary",
    }),
    { precision: 0, recall: 0, f1: 0 },
  );
});

test("auc_roc judgement incl. ties and single-class contract", () => {
  assert.equal(
    call("auc_roc", { y_true: [0, 0, 1, 1], y_scores: [0.1, 0.2, 0.8, 0.9], positive_label: 1 }).value,
    1,
  );
  assert.equal(
    call("auc_roc", { y_true: [1, 1], y_scores: [0.1, 0.2], positive_label: 1 }).value,
    0.5,
  );
  assert.equal(
    call("auc_roc", { y_true: [0, 1], y_scores: [0.5], positive_label: 1 }).value,
    0,
  );
  // Tied scores keep input order (stable sort), as the deleted Python.
  const tied = call("auc_roc", {
    y_true: [1, 0],
    y_scores: [0.5, 0.5],
    positive_label: 1,
  }).value as number;
  assert.equal(tied, 1);
});

test("retrievaluation metrics over encoded item codes", () => {
  assert.equal(
    call("recall_at_k", { relevant: [1, 2, 3], retrieved: [3, 9, 2], k: 2 }).value,
    1 / 3,
  );
  assert.equal(call("recall_at_k", { relevant: [], retrieved: [1], k: 10 }).value, 0);
  assert.equal(
    call("precision_at_k", { relevant: [1, 2], retrieved: [1, 9, 2], k: 3 }).value,
    2 / 3,
  );
  assert.equal(
    call("precision_at_k", { relevant: [1], retrieved: [1], k: 0 }).value,
    0,
  );
  assert.equal(call("mrr", { relevant: [2], retrieved: [9, 8, 2] }).value, 1 / 3);
  assert.equal(call("mrr", { relevant: [2], retrieved: [9] }).value, 0);
  const ndcg = call("ndcg_at_k", {
    relevant_scores: [
      [1, 3],
      [2, 2],
      [3, 1],
    ],
    retrieved: [2, 1, 3],
    k: 3,
  }).value as number;
  const dcg = 2 / Math.log2(2) + 3 / Math.log2(3) + 1 / Math.log2(4);
  const ideal = 3 / Math.log2(2) + 2 / Math.log2(3) + 1 / Math.log2(4);
  assert.ok(Math.abs(ndcg - dcg / ideal) < 1e-15);
  assert.equal(
    call("ndcg_at_k", { relevant_scores: [], retrieved: [1], k: 10 }).value,
    0,
  );
});

test("space guard refuses cross-space payload claim", () => {
  assert.throws(
    () =>
      dispatchEvaluationMetrics({
        space_id: "global_legacy",
        method: "mrr",
        params: { relevant: [1], retrieved: [1], space_id: "other-space" },
      }),
    /space/,
  );
  assert.throws(
    () =>
      dispatchEvaluationMetrics({
        space_id: "global_legacy",
        method: "mrr",
        params: { relevant: [1], retrieved: [1], metrics_space_id: "other" },
      }),
    /space/,
  );
  assert.throws(
    () => dispatchEvaluationMetrics({ space_id: "", method: "mrr", params: {} }),
    /space_id is required/,
  );
});

test("invalid facts fail closed, never a fabricated metric", () => {
  assert.throws(
    () => call("pass_at_k", { num_samples: "10", num_correct: 1, k: 1 }),
    /num_samples/,
  );
  assert.throws(
    () => call("auc_roc", { y_true: [0, 1], y_scores: [0.1, null], positive_label: 1 }),
    /y_scores/,
  );
  assert.throws(() => call("nope"), /unknown evaluation metrics method/);
});
