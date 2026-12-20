import assert from "node:assert/strict";
import test from "node:test";

import { dispatchEvalReport } from "./evaluation-report.ts";

function report(params: Record<string, unknown>) {
  return dispatchEvalReport({
    space_id: "global_legacy",
    method: "report",
    params,
  });
}

const row = (
  outcome: number,
  score: number,
  feedback: number,
  extra: Record<string, unknown> = {},
) => ({
  outcome,
  score,
  feedback,
  feedback_type: 0,
  goal: 0,
  ts: null,
  replan: false,
  escalation: false,
  human: false,
  ...extra,
});

test("empty report zero contract is healthy", () => {
  const out = report({ rows: [], success_outcome: -1, top_n: 5 });
  assert.equal(out.total, 0);
  assert.equal(out.success_rate, 0);
  assert.equal(out.avg_score, 0);
  assert.equal(out.healthy, true);
});

test("rates distributions top failures and by_goal", () => {
  const out = report({
    success_outcome: 0,
    top_n: 5,
    rows: [
      row(0, 1.0, 2, { replan: true }),
      row(0, 0.8, 2, { escalation: true, goal: 1 }),
      row(1, 0.2, 0, { human: true }),
      row(2, 0.5, 1),
      row(1, 0.4, 0),
    ],
  });
  assert.equal(out.total, 5);
  assert.equal(out.success_rate, 0.4);
  assert.ok(Math.abs((out.avg_score as number) - 0.58) < 1e-12);
  assert.deepEqual(out.outcomes, [
    { code: 0, count: 2 },
    { code: 1, count: 2 },
    { code: 2, count: 1 },
  ]);
  assert.deepEqual(out.top_failures, [
    { code: 0, count: 2 },
    { code: 1, count: 1 },
  ]);
  assert.equal(out.healthy, false);
});

test("window filter keeps rows without timestamp", () => {
  const out = report({
    success_outcome: 0,
    top_n: 5,
    since: 100,
    until: 200,
    rows: [
      row(0, 1, 0, { ts: 50 }),
      row(0, 1, 0, { ts: 150 }),
      row(0, 1, 0, { ts: 250 }),
      row(0, 1, 0, { ts: null }),
    ],
  });
  assert.equal(out.total, 2);
});

test("space mismatch and invalid facts fail closed", () => {
  assert.throws(
    () =>
      dispatchEvalReport({
        space_id: "global_legacy",
        method: "report",
        params: { rows: [], space_id: "other" },
      }),
    /space/,
  );
  assert.throws(
    () => report({ rows: [row(0, Number.NaN, 0)], success_outcome: 0 }),
    /finite/,
  );
});
