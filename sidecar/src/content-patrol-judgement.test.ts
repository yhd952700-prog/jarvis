import assert from "node:assert/strict";
import test from "node:test";
import { dispatchContentPatrol } from "./content-patrol-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchContentPatrol({
    space_id: "global_legacy", method: "judge_patrol", params,
  });
}

function entry(extra: Record<string, unknown> = {}) {
  return {
    item_key: -1, item_rank: -1, group_key: 0, group_rank: 0,
    planned: null, done: null, status_done: false,
    due_offset: null, activity_offset: null, ...extra,
  };
}

test("complete, anomalies order, totals, groups", () => {
  const out = call({
    threshold: 2, declared_planned: 99, declared_done: null,
    entries: [
      entry({ item_key: 0, item_rank: 1, planned: 5, done: 7,
        due_offset: 3, activity_offset: 9 }),
      entry({ item_key: 0, item_rank: 1, planned: 5, done: 1,
        activity_offset: 0 }),
      entry({ item_key: 1, item_rank: 0, group_key: 1, group_rank: 1,
        planned: 4, done: 4, due_offset: 30, activity_offset: 30 }),
      entry({ item_key: 1, item_rank: 0, group_key: 1, group_rank: 1,
        planned: 0, done: 0, status_done: true }),
    ],
  });
  assert.deepEqual(out.complete, [true, false, true, true]);
  assert.equal(out.total_planned, 14);
  assert.equal(out.total_done, 12);
  assert.equal(out.progress_pct, 85.7);
  assert.deepEqual(
    (out.anomalies as Array<Record<string, unknown>>).map((a) => a.kind),
    ["duplicate", "duplicate", "over", "declared_planned"],
  );
  assert.deepEqual(out.group_progress, [
    { group_key: 0, planned: 10, done: 8, entries: 2 },
    { group_key: 1, planned: 4, done: 4, entries: 2 },
  ]);
});

test("overdue and stalled only when incomplete", () => {
  const out = call({
    threshold: 2, declared_planned: null, declared_done: null,
    entries: [
      entry({ planned: 6, done: 2, due_offset: 7, activity_offset: 12 }),
      entry({ planned: 6, done: 2, due_offset: 0, activity_offset: 2 }),
      entry({ planned: null, done: null, due_offset: -1,
        activity_offset: -5 }),
    ],
  });
  assert.deepEqual(
    (out.anomalies as Array<Record<string, unknown>>).map((a) => a.kind),
    ["overdue", "stalled"],
  );
  assert.equal(out.progress_pct, 33.3);
});

test("empty and space guard", () => {
  const out = call({
    threshold: 2, declared_planned: 0, declared_done: 0, entries: [],
  });
  assert.deepEqual(out.anomalies, []);
  assert.equal(out.progress_pct, null);
  assert.throws(
    () => dispatchContentPatrol({
      space_id: "global_legacy", method: "judge_patrol",
      params: { space_id: "other", entries: [] },
    }),
    /space/,
  );
});
