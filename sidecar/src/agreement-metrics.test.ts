import assert from "node:assert/strict";
import test from "node:test";

import { dispatchAgreementMetrics } from "./agreement-metrics.ts";

function call(method: string, params: Record<string, unknown> = {}) {
  return dispatchAgreementMetrics({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

test("cohens_kappa judgement incl. zero contracts", () => {
  assert.equal(
    call("cohens_kappa", { annotations_a: [0, 1, 0, 0], annotations_b: [0, 1, 0, 0] }).value,
    1,
  );
  assert.equal(
    call("cohens_kappa", { annotations_a: [0, 0, 0, 0], annotations_b: [1, 1, 1, 1] }).value,
    0,
  );
  assert.equal(
    call("cohens_kappa", { annotations_a: [0], annotations_b: [0, 1] }).value,
    0,
  );
  assert.equal(
    call("cohens_kappa", { annotations_a: [], annotations_b: [] }).value,
    0,
  );
  // Single shared category: chance agreement 1 scores 1.
  assert.equal(
    call("cohens_kappa", { annotations_a: [0, 0], annotations_b: [0, 0] }).value,
    1,
  );
  const v = call("cohens_kappa", {
    annotations_a: [0, 0, 1, 1, 2],
    annotations_b: [0, 1, 1, 1, 2],
  }).value as number;
  assert.ok(Math.abs(v - (0.8 - 0.36) / (1 - 0.36)) < 1e-15);
});

test("fleiss_kappa judgement incl. ragged rows", () => {
  assert.equal(
    call("fleiss_kappa", { annotations_matrix: [[0, 0], [1, 1]] }).value,
    1,
  );
  assert.equal(call("fleiss_kappa", { annotations_matrix: [] }).value, 0);
  assert.equal(call("fleiss_kappa", { annotations_matrix: [[]] }).value, 0);
  // Single-rating rows score P_i 1, as before.
  assert.equal(
    call("fleiss_kappa", { annotations_matrix: [[0], [1]] }).value,
    1,
  );
  const v = call("fleiss_kappa", {
    annotations_matrix: [
      [0, 0, 1],
      [0, 1, 1],
      [1, 1, 1],
    ],
  }).value as number;
  assert.ok(Math.abs(v) < 1e-12);
});

test("krippendorffs_alpha judgement incl. missing ratings", () => {
  assert.equal(
    call("krippendorffs_alpha", { data: [[5, 5], [3, 3], [1, 1]] }).value,
    1,
  );
  assert.equal(call("krippendorffs_alpha", { data: [] }).value, 0);
  assert.equal(
    call("krippendorffs_alpha", { data: [[5, null], [3, 3]] }).value,
    0,
  );
  // Zero expected disagreement scores 1.
  assert.equal(
    call("krippendorffs_alpha", { data: [[2, 2], [2, 2]] }).value,
    1,
  );
  const v = call("krippendorffs_alpha", {
    data: [
      [1, 2],
      [4, 5],
      [7, null],
      [7, 8],
    ],
  }).value as number;
  assert.ok(Math.abs(v - 0.84) < 1e-12);
});

test("majority_vote consensus incl. tie and empty contracts", () => {
  assert.deepEqual(call("majority_vote", { annotations: [0, 0, 1, 0, 1] }), {
    code: 0,
    confidence: 3 / 5,
  });
  // Tie: smallest code (earliest-appearing label) wins.
  assert.deepEqual(call("majority_vote", { annotations: [1, 0, 1, 0] }), {
    code: 0,
    confidence: 0.5,
  });
  assert.deepEqual(call("majority_vote", { annotations: [] }), {
    code: -1,
    confidence: 0,
  });
});

test("space guard and invalid facts fail closed", () => {
  assert.throws(
    () =>
      dispatchAgreementMetrics({
        space_id: "global_legacy",
        method: "majority_vote",
        params: { annotations: [0], agreement_space_id: "other-space" },
      }),
    /space does not match/,
  );
  assert.throws(
    () =>
      dispatchAgreementMetrics({
        space_id: "",
        method: "majority_vote",
        params: { annotations: [0] },
      }),
    /space_id is required/,
  );
  assert.throws(
    () => call("cohens_kappa", { annotations_a: [0.5], annotations_b: [0] }),
    /list of codes/,
  );
  assert.throws(
    () => call("krippendorffs_alpha", { data: [[1, "x"], [2, 2]] }),
    /finite numbers or null/,
  );
  assert.throws(() => call("nope"), /unknown agreement metrics method/);
});
