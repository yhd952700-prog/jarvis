import assert from "node:assert/strict";
import test from "node:test";
import { dispatchProjectSummary } from "./project-summary.ts";

function call(params: Record<string, unknown>, space = "global_legacy") {
  return dispatchProjectSummary({
    space_id: space,
    method: "summarize",
    params,
  }) as Record<string, any>;
}

const stamp = (value: unknown) => ({
  kind: "float",
  value,
  truthy: Boolean(value),
  type_name: "float",
});
const none = { kind: "none", truthy: false, type_name: "NoneType" };

function goal(over: Record<string, unknown> = {}) {
  return {
    has_goal_id: true,
    has_state: true,
    tasks: {
      kind: "list",
      count: 3,
      entries: [
        { is_dict: true, status: "completed" },
        { is_dict: true, status: "completed_unattributed" },
        { is_dict: true, status: "failed" },
      ],
    },
    artifacts: {
      kind: "list",
      entries: [
        {
          is_str: true,
          strip_nonempty: true,
          normalized_nonempty: true,
          dedupe_key: "k1",
          owner_truthy: true,
          owner_stripped_nonempty: true,
        },
        {
          is_str: true,
          strip_nonempty: true,
          normalized_nonempty: true,
          dedupe_key: "k1",
          owner_truthy: false,
          owner_stripped_nonempty: false,
        },
        {
          is_str: false,
          strip_nonempty: false,
          normalized_nonempty: false,
          dedupe_key: "",
          owner_truthy: false,
          owner_stripped_nonempty: false,
        },
      ],
    },
    owners_is_dict: true,
    owner_explicit: true,
    updated: stamp(50),
    created: stamp(40),
    ...over,
  };
}

test("counts, dedupe, owner choice, last activity", () => {
  const out = call({
    sort: false,
    projects: [
      {
        preview: false,
        updated: stamp(10),
        created: stamp(5),
        goals: [goal()],
      },
    ],
  });
  assert.equal(out.entries[0].goal_count, 1);
  assert.deepEqual(out.entries[0].last_activity, {
    kind: "float",
    value: 50,
  });
  assert.equal(out.entries[0].output_count, 1);
  assert.deepEqual(out.entries[0].outputs, [
    { goal: 0, artifact: 0, owner: "artifact" },
  ]);
  assert.equal(out.entries[0].outputs_capped, false);
  assert.deepEqual(out.entries[0].goals[0], {
    task_count: 3,
    completed_tasks: 2,
    failed_tasks: 1,
    artifact_indices: [0, 1],
    owners_is_dict: true,
  });
  assert.deepEqual(out.order, [0]);
});

test("preview truncates at 20 and sort is stable descending", () => {
  const many = goal({
    artifacts: {
      kind: "list",
      entries: Array.from({ length: 25 }, (_, i) => ({
        is_str: true,
        strip_nonempty: true,
        normalized_nonempty: true,
        dedupe_key: `k${i}`,
        owner_truthy: false,
        owner_stripped_nonempty: false,
      })),
    },
    updated: none,
    created: none,
  });
  const out = call({
    sort: true,
    projects: [
      { preview: true, updated: stamp(1), created: stamp(1), goals: [many] },
      { preview: true, updated: stamp(9), created: stamp(9), goals: [] },
      { preview: true, updated: stamp(9), created: stamp(9), goals: [] },
    ],
  });
  assert.equal(out.entries[0].output_count, 25);
  assert.equal(out.entries[0].outputs.length, 20);
  assert.equal(out.entries[0].outputs_capped, true);
  assert.deepEqual(out.order, [1, 2, 0]);
});

test("string stamps parse like Python float, bad stamps skipped", () => {
  const out = call({
    sort: false,
    projects: [
      {
        preview: false,
        updated: { kind: "str", value: " 1_2.5 ", truthy: true, type_name: "str" },
        created: { kind: "str", value: "junk", truthy: true, type_name: "str" },
        goals: [],
      },
    ],
  });
  assert.deepEqual(out.entries[0].last_activity, {
    kind: "float",
    value: 12.5,
  });
});

test("space mismatch and unknown method refused", () => {
  assert.throws(
    () => call({ projects: [], project_summary_space_id: "other" }),
    (e: any) => e.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchProjectSummary({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    (e: any) => e.reason === "unknown_method",
  );
});
