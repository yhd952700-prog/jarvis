import assert from "node:assert/strict";
import test from "node:test";
import { dispatchPluginList } from "./plugin-list.ts";

function call(
  params: Record<string, unknown>,
  space = "global_legacy",
) {
  return dispatchPluginList({
    space_id: space,
    method: "resolve",
    params,
  }) as Record<string, unknown>;
}

function reason(params: Record<string, unknown>): string {
  try {
    call(params);
  } catch (error) {
    return (error as { reason: string }).reason;
  }
  throw new Error("expected refusal");
}

const FACTS = [
  { activatable: true, active: false, builtin: false },
  { activatable: false, active: false, builtin: false },
  { activatable: false, active: true, builtin: false },
  { activatable: false, active: false, builtin: true },
  { activatable: true, active: true, builtin: true },
  { activatable: false, active: false, builtin: false },
];

test("enable list keeps activatable/active/builtin, order kept", () => {
  assert.deepEqual(call({ plugin_facts: FACTS }), {
    visible_indices: [0, 2, 3, 4],
    total: 4,
    active: 2,
    hidden: 2,
  });
});

test("empty and all-hidden registries", () => {
  assert.deepEqual(call({ plugin_facts: [] }), {
    visible_indices: [],
    total: 0,
    active: 0,
    hidden: 0,
  });
  assert.deepEqual(
    call({
      plugin_facts: [
        { activatable: false, active: false, builtin: false },
      ],
    }),
    { visible_indices: [], total: 0, active: 0, hidden: 1 },
  );
});

test("malformed facts fail closed to empty registry", () => {
  assert.deepEqual(call({}), {
    visible_indices: [],
    total: 0,
    active: 0,
    hidden: 0,
  });
  // Truthy non-booleans do not count; only exact true.
  assert.deepEqual(
    call({
      plugin_facts: [
        { activatable: 1, active: "yes", builtin: null },
        null,
        "x",
      ],
    }),
    { visible_indices: [], total: 0, active: 0, hidden: 3 },
  );
});

test("space guard and unknown method refuse", () => {
  assert.equal(
    reason({ space_id: "other-space", plugin_facts: FACTS }),
    "space_mismatch",
  );
  assert.equal(
    reason({ plugin_list_space_id: "other-space", plugin_facts: FACTS }),
    "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchPluginList({
        space_id: "global_legacy",
        method: "bogus",
        params: {},
      }),
    (error: unknown) =>
      (error as { reason: string }).reason === "unknown_method",
  );
  assert.throws(
    () =>
      dispatchPluginList({
        space_id: " ",
        method: "resolve",
        params: {},
      }),
    (error: unknown) =>
      (error as { reason: string }).reason === "space_missing",
  );
});
