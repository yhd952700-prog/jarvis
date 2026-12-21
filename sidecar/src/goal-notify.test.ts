import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchGoalNotify,
  GoalNotifyCoreError,
} from "./goal-notify.ts";

const base = {
  state: { kind: "string", value: "completed", truthy: true },
  failed_raw: { kind: "missing", value: null },
  tasks: { kind: "missing", items: [] },
  artifacts: { kind: "missing", items: [] },
  needs_artifact: false,
};
const call = (params: Record<string, unknown>) =>
  dispatchGoalNotify({
    space_id: "global_legacy",
    method: "classify",
    params: { ...base, ...params },
  });

test("classify: five outcomes in old branch order", () => {
  assert.equal(call({}).outcome, "completed");
  assert.equal(
    call({ failed_raw: { kind: "int", value: "2" } }).outcome,
    "completed_with_failures",
  );
  assert.equal(call({ needs_artifact: true }).outcome, "completed_no_artifact");
  assert.equal(
    call({
      needs_artifact: true,
      artifacts: {
        kind: "list",
        items: [{ kind: "string", strip_nonempty: true }],
      },
    }).outcome,
    "completed",
  );
  const cancelled = { kind: "string", value: " Cancelled ", truthy: true };
  assert.equal(call({ state: cancelled }).outcome, "stopped");
  const failed = { kind: "string", value: "failed", truthy: true };
  assert.equal(call({ state: failed }).outcome, "not_completed");
});

test("classify: failed count summary parse and task fallback quirks", () => {
  assert.equal(
    call({ failed_raw: { kind: "string", value: " +1_0 " } }).failed_tasks,
    "10",
  );
  assert.equal(
    call({ failed_raw: { kind: "float", value: -2.9 } }).failed_tasks,
    "-2",
  );
  assert.equal(
    call({ failed_raw: { kind: "bool", value: true } }).failed_tasks,
    "1",
  );
  const tasks = {
    kind: "list",
    items: [
      { is_dict: true, status: { kind: "string", value: "failed", truthy: true } },
      { is_dict: true, status: { kind: "string", value: "Failed", truthy: true } },
      { is_dict: false, status: { kind: "missing", value: null, truthy: false } },
    ],
  };
  assert.equal(
    call({ failed_raw: { kind: "string", value: "junk" }, tasks }).failed_tasks,
    "1",
  );
  assert.equal(
    call({ failed_raw: { kind: "float", value: "nan" }, tasks }).failed_tasks,
    "1",
  );
  const overflow = call({ failed_raw: { kind: "float", value: "inf" } });
  assert.equal(overflow.error, "overflow");
  assert.equal(overflow.outcome, null);
});

test("classify: artifact counting quirks", () => {
  const artifacts = {
    kind: "list",
    items: [
      { kind: "string", strip_nonempty: true },
      { kind: "string", strip_nonempty: false },
      {
        kind: "dict",
        path: { kind: "string", strip_nonempty: true, truthy: true },
        exists: { kind: "bool", value: false },
      },
      {
        kind: "dict",
        path: { kind: "int", strip_nonempty: false, truthy: true },
        exists: { kind: "int", value: "0" },
      },
      { kind: "other" },
    ],
  };
  assert.equal(call({ artifacts }).artifact_count, 2);
});

test("space guard refuses cross-space claim", () => {
  assert.throws(
    () =>
      dispatchGoalNotify({
        space_id: "global_legacy",
        method: "classify",
        params: { ...base, goal_notify_space_id: "other" },
      }),
    (error: unknown) =>
      error instanceof GoalNotifyCoreError &&
      error.reason === "space_mismatch",
  );
});
