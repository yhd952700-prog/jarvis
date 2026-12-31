import assert from "node:assert/strict";
import test from "node:test";

import {
  BenchmarkJudgementCoreError,
  dispatchBenchmarkJudgement,
} from "./benchmark-judgement.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchBenchmarkJudgement({
    space_id: "global_legacy",
    method,
    params,
  }) as any;

const run = (type: string, status: string, started: number[], score = 0, duration = 0) =>
  ({ type, status, started, score, duration });

test("list: filter, started desc stable, python slice", () => {
  const out = call("list", {
    runs: [
      run("performance", "completed", [50]),
      run("quality", "completed", [57]),
      run("performance", "failed", [57]),
      run("performance", "completed", []),
    ],
    type_filter_truthy: true, type_filter: "performance",
    status_filter_truthy: false, status_filter: null,
    limit: 2, offset: 0,
  });
  assert.equal(out.total, 3);
  assert.deepEqual(out.indices, [2, 0]);
  const neg = call("list", {
    runs: [run("cost", "pending", [49]), run("cost", "pending", [50])],
    type_filter_truthy: false, type_filter: null,
    status_filter_truthy: false, status_filter: null,
    limit: -1, offset: -1,
  });
  assert.deepEqual(neg.indices, []);
  const never = call("list", {
    runs: [run("cost", "pending", [49])],
    type_filter_truthy: true, type_filter: null,
    status_filter_truthy: false, status_filter: null,
    limit: 20, offset: 0,
  });
  assert.equal(never.total, 0);
});

test("compare: missing order, empty, tie winner first, nan quirk", () => {
  const missing = call("compare", {
    slots: [
      { present: true, score: 1, duration: 5 },
      { present: false, score: null, duration: null },
      { present: false, score: null, duration: null },
    ],
  });
  assert.equal(missing.error, "not_found");
  assert.equal(missing.missing_index, 1);
  assert.equal(call("compare", { slots: [] }).error, "empty");
  const tie = call("compare", {
    slots: [
      { present: true, score: 9, duration: 5 },
      { present: true, score: 9, duration: 3 },
    ],
  });
  assert.equal(tie.best_score, 9);
  assert.equal(tie.fastest_ms, 3);
  assert.equal(tie.winner_index, 0);
  const nan = call("compare", {
    slots: [
      { present: true, score: { special: "nan" }, duration: 5 },
      { present: true, score: 9, duration: 3 },
    ],
  });
  assert.deepEqual(nan.best_score, { special: "nan" });
  assert.equal(nan.winner_index, 0);
});

test("report: filter, avg, by_type all five", () => {
  const out = call("report", {
    runs: [
      run("performance", "completed", [], 10),
      run("performance", "completed", [], 20),
      run("quality", "completed", [], 7),
    ],
    type_filter_truthy: false, type_filter: null,
  });
  assert.equal(out.total_runs, 3);
  assert.ok(Math.abs(out.avg_score - 37 / 3) < 1e-12);
  assert.equal(out.by_type.performance.count, 2);
  assert.equal(out.by_type.performance.avg_score, 15);
  assert.equal(out.by_type.cost.count, 0);
  // Empty-set average is int 0 in Python, carried as the
  // int-zero marker (the adapter decodes it back to int 0).
  assert.deepEqual(out.by_type.cost.avg_score, { special: "int-zero" });
  const filtered = call("report", {
    runs: [run("performance", "completed", [], 10), run("quality", "completed", [], 7)],
    type_filter_truthy: true, type_filter: "quality",
  });
  assert.equal(filtered.total_runs, 1);
  assert.equal(filtered.avg_score, 7);
  assert.equal(filtered.by_type.performance.count, 0);
});

test("baseline: presence judgement", () => {
  assert.equal(call("baseline", { present: true }).present, true);
  assert.equal(call("baseline", { present: false }).present, false);
});

test("space claim mismatch refused", () => {
  assert.throws(
    () => call("list", { runs: [], space_id: "other-space" }),
    BenchmarkJudgementCoreError,
  );
});
