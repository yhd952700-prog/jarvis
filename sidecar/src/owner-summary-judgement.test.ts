// Owner summary judgement core tests (dual273 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  OwnerSummaryCoreError,
  dispatchOwnerSummary,
} from "./owner-summary-judgement.ts";

const okRows = [
  { ok: true, count: "3" },
  { ok: true, count: "1" },
  { ok: true, count: "4" },
  { ok: true, count: "7" },
  { ok: true, count: "2" },
];

test("five counts, window and availability", () => {
  const out = dispatchOwnerSummary({
    space_id: "global_legacy",
    method: "summary",
    params: {
      phase: "summary",
      generated_kind: "finite",
      generated_value: 1000000,
      rows: okRows,
    },
  }) as Record<string, unknown>;
  assert.equal(out.available, true);
  assert.equal(out.completed_since_kind, "finite");
  assert.equal(out.completed_since_value, 1000000 - 86400);
  const rows = out.rows as Record<string, unknown>[];
  assert.deepEqual(
    rows.map((r) => r.key),
    ["pending_approvals", "failed_tasks", "running_tasks",
     "completed_last_24h", "unread_notifications"]);
  assert.deepEqual(
    rows.map((r) => r.source),
    ["workflow_approvals", "task_ledger", "task_ledger",
     "task_ledger", "notifications"]);
  assert.equal(rows[0].count, "3");
});

test("failed row is null count with fixed error", () => {
  const rows = okRows.map((r, i) =>
    i === 1 ? { ok: false, count: null } : r);
  const out = dispatchOwnerSummary({
    space_id: "global_legacy",
    method: "summary",
    params: {
      phase: "summary",
      generated_kind: "finite",
      generated_value: 10,
      rows,
    },
  }) as Record<string, unknown>;
  assert.equal(out.available, false);
  const verdict = (out.rows as Record<string, unknown>[])[1];
  assert.equal(verdict.count, null);
  assert.equal(verdict.available, false);
  assert.equal(verdict.error, "暂时读不到，请稍后重试。");
});

test("payload space claim refused", () => {
  assert.throws(
    () => dispatchOwnerSummary({
      space_id: "global_legacy",
      method: "summary",
      params: {
        phase: "summary",
        space_id: "other",
        generated_kind: "finite",
        generated_value: 1,
        rows: okRows,
      },
    }),
    OwnerSummaryCoreError);
});
