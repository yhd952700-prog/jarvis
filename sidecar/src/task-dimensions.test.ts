import assert from "node:assert/strict";
import test from "node:test";
import { dispatchTaskDimensions } from "./task-dimensions.ts";

const pct = (v: number) => ({ t: "value", v });

function call(method: string, params: Record<string, unknown>) {
  return dispatchTaskDimensions({
    space_id: "global_legacy", method, params,
  }) as Record<string, any>;
}

test("completion terminal rate", () => {
  const out = call("completion", { codes: [0, 0, 1, 3, 4] });
  assert.equal(out.error, null);
  assert.equal(out.total, 5);
  assert.equal(out.completed, 2);
  assert.equal(out.terminal, 3);
  assert.equal(out.open, 1);
  assert.equal(out.completion_rate_terminal, "0.6667");
  assert.equal(out.completion_rate_all, "0.4");
});

test("completion no terminal is null rate", () => {
  const out = call("completion", { codes: [3, 4] });
  assert.equal(out.completion_rate_terminal, null);
  assert.equal(out.completion_rate_all, "0");
});

test("cycle stats sample excluded mean", () => {
  const out = call("cycle", {
    hours: [24, null, 48], p50: pct(36), p90: pct(45.6),
  });
  assert.equal(out.error, null);
  assert.equal(out.sample, 2);
  assert.equal(out.excluded_no_time, 1);
  assert.equal(out.p50_hours, "36");
  assert.equal(out.p90_hours, "45.6");
  assert.equal(out.mean_hours, "36");
});

test("cycle empty sample nulls", () => {
  const out = call("cycle", { hours: [null], p50: pct(0), p90: pct(0) });
  assert.equal(out.sample, 0);
  assert.equal(out.excluded_no_time, 1);
  assert.equal(out.p50_hours, null);
  assert.equal(out.mean_hours, null);
});

test("dimensions groups sorted by rank", () => {
  const row = (over: Record<string, unknown>) => ({
    code: 4, status_index: 0, status_rank: 0,
    assignee_index: 0, assignee_rank: 0,
    space_index: 0, space_rank: 0,
    cycle_completed: false, hours: null, unhashable: false,
    ...over,
  });
  const out = call("dimensions", {
    rows: [
      row({ code: 0, status_index: 1, status_rank: 1,
            assignee_index: 1, assignee_rank: 1,
            cycle_completed: true, hours: 24 }),
      row({ code: 1, status_index: 0, status_rank: 0,
            assignee_index: 0, assignee_rank: 0 }),
    ],
    overall: { p50: pct(24), p90: pct(24) },
    assignee_groups: [
      { index: 0, rank: 0, p50: pct(0), p90: pct(0) },
      { index: 1, rank: 1, p50: pct(24), p90: pct(24) },
    ],
    space_groups: [{ index: 0, rank: 0, p50: pct(24), p90: pct(24) }],
  });
  assert.equal(out.error, null);
  assert.deepEqual(out.status_distribution, [[0, 1], [1, 1]]);
  assert.equal(out.cycle.sample, 1);
  assert.equal(out.by_assignee[0].index, 0);
  assert.equal(out.by_assignee[0].failed, 1);
  assert.equal(out.by_assignee[1].completed, 1);
  assert.equal(out.by_space[0].total, 2);
});

test("space mismatch refused", () => {
  assert.throws(
    () => dispatchTaskDimensions({
      space_id: "global_legacy", method: "completion",
      params: { codes: [], space_id: "other" },
    }),
    /space/);
});
