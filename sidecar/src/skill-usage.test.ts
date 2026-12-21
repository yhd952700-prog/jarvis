import assert from "node:assert/strict";
import test from "node:test";
import { dispatchSkillUsage } from "./skill-usage.ts";

function aggregate(rows: Record<string, unknown>[]) {
  return dispatchSkillUsage({
    space_id: "global_legacy",
    method: "aggregate",
    params: { rows },
  }) as Record<string, unknown>;
}

function row(over: Record<string, unknown> = {}) {
  return {
    kind: "row",
    skill: 0,
    skill_order: 0,
    event: "start",
    status_ok: false,
    ts_rank: 0,
    ...over,
  };
}

test("counts, last run/status conditional update, sort and totals", () => {
  const out = aggregate([
    row({ skill: 0, skill_order: 1, event: "start", ts_rank: 2 }),
    row({ skill: 1, skill_order: 0, event: "start", ts_rank: 1 }),
    row({ skill: 1, skill_order: 0, event: "start", ts_rank: 3 }),
    row({ skill: 0, skill_order: 1, event: "finish", status_ok: true, ts_rank: 2 }),
    row({ skill: 0, skill_order: 1, event: "finish", status_ok: false, ts_rank: 1 }),
    row({ skill: 0, skill_order: 1, event: "approval_requested", ts_rank: 9 }),
    row({ skill: 2, skill_order: 2, event: "other", ts_rank: 5 }),
    { kind: "skip" },
    row({ skill: -1, skill_order: -1, event: "start", ts_rank: 9 }),
  ]);
  assert.equal(out.total_runs_started, 3);
  assert.equal(out.total_runs_finished, 2);
  const skills = out.skills as Record<string, unknown>[];
  assert.deepEqual(skills.map((s) => s.skill), [1, 0, 2]);
  assert.equal(skills[1].runs_started, 1);
  assert.equal(skills[1].runs_finished, 2);
  assert.equal(skills[1].runs_ok, 1);
  assert.equal(skills[1].runs_failed, 1);
  assert.equal(skills[1].approval_requests, 1);
  assert.equal(skills[1].last_run_row, 3);
  assert.equal(skills[1].last_status_row, 3);
  assert.equal(skills[1].first_row, 0);
  assert.equal(skills[2].runs_started, 0);
  assert.equal(skills[2].last_run_row, -1);
  assert.equal(skills[2].last_status_row, -1);
});

test("empty rows and old non-dict row error in sequence", () => {
  assert.deepEqual(aggregate([]), {
    skills: [],
    total_runs_started: 0,
    total_runs_finished: 0,
  });
  const out = aggregate([row(), { kind: "error", code: "attribute" }, row()]);
  assert.deepEqual(out.error, { code: "attribute", row_index: 1 });
});

test("space guard refuses cross-space payload claim", () => {
  assert.throws(
    () =>
      dispatchSkillUsage({
        space_id: "global_legacy",
        method: "aggregate",
        params: { rows: [], skill_usage_space_id: "space-2" },
      }),
    /space/,
  );
});
