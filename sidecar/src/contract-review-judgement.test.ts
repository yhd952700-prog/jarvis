import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchContractReview,
  ContractReviewCoreError,
} from "./contract-review-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchContractReview({
    space_id: "global_legacy",
    method: "contract_review",
    params,
  });
}

const NEEDLE_COUNTS = [3, 3, 3, 4, 4, 4, 2, 3, 2, 4, 3, 2];

function categories(
  hitsByIndex: Record<number, number[]>,
) {
  return NEEDLE_COUNTS.map((count, index) => ({
    hits: hitsByIndex[index]
      ?? Array.from({ length: count }, () => -1),
    needle_lens: Array.from({ length: count }, () => 5),
  }));
}

test("short-text gate boundary", () => {
  assert.deepEqual(call({ phase: "gate", stripped_len: 19 }),
    { action: "raise_short" });
  assert.deepEqual(call({ phase: "gate", stripped_len: 20 }),
    { action: "ok" });
  assert.deepEqual(call({ phase: "gate", stripped_len: 0 }),
    { action: "raise_short" });
});

test("first needle in table order wins, not earliest", () => {
  const verdict = call({
    phase: "review",
    title_len: 3,
    // Governing Law: second needle hits earlier than first.
    categories: categories({ 0: [100, 10, -1] }),
  });
  assert.deepEqual(verdict.findings, [{
    category: "Governing Law",
    risk: "review",
    offset: 100,
    excerpt_start: 40,
    excerpt_end: 165,
  }]);
  assert.equal(verdict.high_risk_count, 0);
  assert.equal(
    (verdict.not_found_categories as string[]).length, 11);
});

test("high-risk grading, missing list, title truncation", () => {
  const verdict = call({
    phase: "review",
    title_len: 500,
    categories: categories({
      1: [-1, 30, -1],
      8: [0, -1],
      11: [-1, 7],
    }),
  });
  assert.equal(verdict.title_len, 120);
  assert.equal(verdict.high_risk_count, 1);
  assert.deepEqual(
    (verdict.findings as Array<Record<string, unknown>>)
      .map((f) => [f.category, f.risk, f.offset,
        f.excerpt_start]),
    [
      ["Termination For Convenience", "high", 30, 0],
      ["Confidentiality", "review", 0, 0],
      ["Arbitration", "review", 7, 0],
    ]);
  assert.equal(
    (verdict.not_found_categories as string[]).length, 9);
});

test("no hits: all twelve missing", () => {
  const verdict = call({
    phase: "review", title_len: 0, categories: categories({}),
  });
  assert.deepEqual(verdict.findings, []);
  assert.equal(verdict.high_risk_count, 0);
  assert.equal(
    (verdict.not_found_categories as string[]).length, 12);
  assert.equal(verdict.title_len, 0);
});

test("bad facts and space guard fail closed", () => {
  assert.throws(
    () => call({ phase: "gate", stripped_len: "20" }),
    ContractReviewCoreError);
  assert.throws(
    () => call({
      phase: "review", title_len: 1, categories: [],
    }),
    ContractReviewCoreError);
  assert.throws(
    () => call({
      phase: "review",
      title_len: 1,
      categories: categories({ 0: [1, 2] }),
    }),
    ContractReviewCoreError);
  assert.throws(
    () => dispatchContractReview({
      space_id: "global_legacy",
      method: "contract_review",
      params: { phase: "gate", stripped_len: 30, space_id: "x" },
    }),
    ContractReviewCoreError);
  assert.throws(
    () => dispatchContractReview({
      space_id: "",
      method: "contract_review",
      params: { phase: "gate", stripped_len: 30 },
    }),
    ContractReviewCoreError);
});
