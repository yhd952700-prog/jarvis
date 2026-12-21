import assert from "node:assert/strict";
import test from "node:test";

import { dispatchPlannerContract } from "./planner-contract.ts";

function validate(params: Record<string, unknown>) {
  return dispatchPlannerContract({
    space_id: "global_legacy",
    method: "validate",
    params,
  });
}

const base = {
  has_provider: true,
  available_capabilities: ["file_write", "python_compute"],
  tasks: [
    { capability_id: "file_write", present_keys: ["path"] },
    { capability_id: "python_compute", present_keys: ["expression"] },
  ],
  input_requirements: null,
};

test("executable plan passes", () => {
  assert.deepEqual(validate(base), { status: "pass" });
});

test("missing capabilities deduplicated and sorted", () => {
  assert.deepEqual(
    validate({
      ...base,
      tasks: [
        { capability_id: "search", present_keys: [] },
        { capability_id: "memory", present_keys: [] },
        { capability_id: "search", present_keys: [] },
      ],
    }),
    { status: "missing", missing: ["memory", "search"] },
  );
});

test("null capability counts as missing", () => {
  assert.deepEqual(
    validate({ ...base, tasks: [{ capability_id: null, present_keys: [] }] }),
    { status: "missing", missing: [null] },
  );
});

test("no provider or empty registry refuses nothing", () => {
  const doomed = [{ capability_id: "search", present_keys: [] }];
  assert.deepEqual(validate({ ...base, has_provider: false, tasks: doomed }),
    { status: "pass" });
  assert.deepEqual(
    validate({ ...base, available_capabilities: [], tasks: doomed }),
    { status: "pass" });
});

test("input layer reports first doomed task with default table", () => {
  assert.deepEqual(
    validate({
      ...base,
      tasks: [
        { capability_id: "python_compute", present_keys: ["goal"] },
        { capability_id: "python_compute", present_keys: [] },
      ],
    }),
    {
      status: "input",
      task_index: 0,
      capability_id: "python_compute",
      required: ["code", "expression"],
    },
  );
});

test("empty requirements disable input layer", () => {
  assert.deepEqual(
    validate({
      ...base,
      input_requirements: {},
      tasks: [{ capability_id: "python_compute", present_keys: ["goal"] }],
    }),
    { status: "pass" },
  );
});

test("cross-space claim refused", () => {
  assert.throws(
    () => validate({ ...base, planner_contract_space_id: "space-other" }),
    /space does not match/,
  );
});

test("malformed facts fail closed", () => {
  assert.throws(() => validate({ ...base, has_provider: "yes" }),
    /has_provider/);
  assert.throws(
    () => validate({ ...base, tasks: [{ capability_id: 7, present_keys: [] }] }),
    /capability_id/);
});
