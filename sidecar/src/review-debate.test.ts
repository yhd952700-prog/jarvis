import assert from "node:assert/strict";
import test from "node:test";

import { dispatchReviewDebate } from "./review-debate.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchReviewDebate({ space_id: "space-a", method, params });
}

test("judge_stats aggregates Agno compute_stats form and passes", () => {
  const out = call("judge_stats", {
    author_id: "bot-author",
    votes: [
      { reviewer_id: "bot-b", score: 9, passed: true, reason: "solid" },
      { reviewer_id: "bot-c", score: 8, passed: true, reason: "ok" },
      { reviewer_id: "bot-d", score: 7, passed: false, reason: "thin" },
    ],
  });
  assert.equal(out.verdict, "pass");
  assert.equal(out.count, 3);
  assert.ok(Math.abs((out.pass_rate as number) - 200 / 3) < 1e-9);
  assert.equal(out.avg_score, 8);
  assert.equal(out.min_score, 7);
  assert.equal(out.max_score, 9);
  assert.equal(out.std_dev_score, 1);
});

test("judge_stats split panel escalates, low panel fails", () => {
  const split = call("judge_stats", {
    votes: [
      { reviewer_id: "b", score: 10, passed: true, reason: "great" },
      { reviewer_id: "c", score: 1, passed: false, reason: "wrong" },
    ],
  });
  assert.equal(split.verdict, "escalate");
  const low = call("judge_stats", {
    votes: [
      { reviewer_id: "b", score: 5, passed: false, reason: "weak" },
      { reviewer_id: "c", score: 6, passed: false, reason: "weak" },
    ],
  });
  assert.equal(low.verdict, "fail");
});

test("judge_stats rejects self-review, duplicates, bad scores", () => {
  assert.throws(
    () => call("judge_stats", {
      author_id: "a",
      votes: [{ reviewer_id: "a", score: 9, passed: true, reason: "mine" }],
    }),
    /own deliverable/,
  );
  assert.throws(
    () => call("judge_stats", {
      votes: [
        { reviewer_id: "b", score: 9, passed: true, reason: "x" },
        { reviewer_id: "b", score: 9, passed: true, reason: "y" },
      ],
    }),
    /twice/,
  );
  assert.throws(
    () => call("judge_stats", {
      votes: [{ reviewer_id: "b", score: 11, passed: true, reason: "x" }],
    }),
    /1-10/,
  );
  assert.throws(() => call("judge_stats", { votes: [] }), /at least one/);
});

test("guardrail_verdict CrewAI contract fail-closed", () => {
  assert.deepEqual(
    call("guardrail_verdict", {
      result: { valid: true, feedback: null },
      original_ref: "artifact-1",
    }),
    { success: true, result: "artifact-1", error: null },
  );
  assert.deepEqual(
    call("guardrail_verdict", {
      result: { valid: false, feedback: "missing sources" },
      original_ref: "artifact-1",
    }),
    { success: false, result: null, error: "missing sources" },
  );
  const malformed = call("guardrail_verdict", { result: { valid: "yes" } });
  assert.equal(malformed.success, false);
});

test("debate_consensus plurality, tie, awaiting, cleared votes", () => {
  const base = {
    participants: ["a", "b", "c"],
    candidates: [
      { id: "cand-1", author_id: "a" },
      { id: "cand-2", author_id: "b" },
    ],
  };
  const win = call("debate_consensus", {
    ...base,
    votes: [
      { voter_id: "a", candidate_id: "cand-2" },
      { voter_id: "b", candidate_id: "cand-1" },
      { voter_id: "c", candidate_id: "cand-1" },
    ],
  });
  assert.equal(win.consensus, true);
  assert.equal(win.winner_id, "cand-1");
  const awaiting = call("debate_consensus", {
    ...base,
    votes: [{ voter_id: "c", candidate_id: "cand-1" }],
  });
  assert.equal(awaiting.reason, "awaiting_votes");
  const cleared = call("debate_consensus", {
    ...base,
    votes_cleared: true,
    votes: [{ voter_id: "c", candidate_id: "cand-1" }],
  });
  assert.equal(cleared.voted, 0);
  assert.throws(
    () => call("debate_consensus", {
      ...base,
      votes: [{ voter_id: "a", candidate_id: "cand-1" }],
    }),
    /own candidate/,
  );
});

test("space guard refuses mismatch and missing space", () => {
  assert.throws(
    () => dispatchReviewDebate({
      space_id: "space-a",
      method: "judge_stats",
      params: { space_id: "space-b", votes: [] },
    }),
    /does not match/,
  );
  assert.throws(
    () => dispatchReviewDebate({ method: "judge_stats", params: {} }),
    /space_id is required/,
  );
});
