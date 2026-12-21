import assert from "node:assert/strict";
import test from "node:test";

import { dispatchTeamSummary } from "./team-summary.ts";

const okStatus = (phase: boolean[]) => ({
  kind: "ok",
  phases: phase.map((value) => ({ kind: "bool", value })),
});
const okLine = { kind: "ok" };
const okLineError = (present: boolean) => ({ kind: "ok", present });
const okEntry = {
  kind: "ok",
  result_present: false,
  sources_present: false,
  artifacts_present: false,
  error_present: false,
};

test("summarize buckets, lines and counts", () => {
  const out = dispatchTeamSummary({
    space_id: "global_legacy",
    method: "summarize",
    params: {
      tasks: [
        { status: okStatus([true, false, false, false]),
          line_head: okLine, line_error: okLineError(false),
          line_status: okLine, entry: okEntry },
        { status: okStatus([false, true, false, false]),
          line_head: okLine, line_error: okLineError(true),
          line_status: okLine, entry: okEntry },
        { status: okStatus([false, false, false, true]),
          line_head: okLine, line_error: okLineError(false),
          line_status: okLine, entry: okEntry },
        { status: okStatus([false, false, false, false]),
          line_head: okLine, line_error: okLineError(false),
          line_status: okLine, entry: okEntry },
      ],
    },
  });
  assert.deepEqual(out.completed, [0]);
  assert.deepEqual(out.failed, [1]);
  assert.deepEqual(out.pending, [2]);
  assert.equal(out.done_count, 1);
  assert.equal(out.unfinished_count, 2);
  assert.deepEqual(out.lines, [
    { index: 1, kind: "failed", error_fallback: false },
    { index: 2, kind: "pending", error_fallback: false },
  ]);
});

test("team_summary buckets and escalated count", () => {
  const member = (failed: boolean, running: boolean, esc: boolean) => ({
    failed_status: { kind: "bool", value: failed },
    failed_entry: { kind: "ok" },
    running_state: { kind: running ? "present" : "none" },
    running_entry: { kind: "ok", title_present: true,
      step_index_present: false, step_total_present: true },
    escalated_truthy: { kind: "bool", value: esc },
  });
  const out = dispatchTeamSummary({
    space_id: "global_legacy",
    method: "team_summary",
    params: { members: [member(true, false, true),
      member(false, true, false), member(true, true, false)] },
  });
  assert.equal(out.total_members, 3);
  assert.deepEqual(out.failed, [0, 2]);
  assert.deepEqual(out.running, [1, 2]);
  assert.equal(out.escalated_count, 1);
});

test("space mismatch refused", () => {
  assert.throws(
    () => dispatchTeamSummary({
      space_id: "global_legacy",
      method: "summarize",
      params: { space_id: "other", tasks: [] },
    }),
    /space/,
  );
});

test("python error fact replayed in phase order", () => {
  assert.throws(
    () => dispatchTeamSummary({
      space_id: "global_legacy",
      method: "summarize",
      params: {
        tasks: [{
          status: { kind: "error", error_type: "KeyError",
            message: "'status'", key: "status" },
          line_head: okLine, line_error: okLineError(false),
          line_status: okLine, entry: okEntry,
        }],
      },
    }),
    (error: Error & { reason?: string }) =>
      error.reason === "python_error_KeyError",
  );
});
