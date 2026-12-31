import assert from "node:assert/strict";
import test from "node:test";
import { dispatchOwnerEntries } from "./owner-entries.ts";

function call(
  params: Record<string, unknown>,
  space = "global_legacy",
) {
  return dispatchOwnerEntries({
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
  { internal: false, merged: false },
  { internal: true, merged: false },
  { internal: true, merged: true },
  { internal: false, merged: true },
  { internal: false, merged: false },
];

test("owner view hides internal and merged entries, order kept", () => {
  assert.deepEqual(
    call({ include_internal: false, entry_facts: FACTS }),
    {
      visible_indices: [0, 4],
      count: 2,
      total_registered: 5,
      internal_filtered: 2,
      merged_filtered: 1,
    },
  );
});

test("include_internal returns every entry, counts unchanged", () => {
  assert.deepEqual(
    call({ include_internal: true, entry_facts: FACTS }),
    {
      visible_indices: [0, 1, 2, 3, 4],
      count: 5,
      total_registered: 5,
      internal_filtered: 2,
      merged_filtered: 1,
    },
  );
});

test("malformed facts fail closed to empty registry", () => {
  assert.deepEqual(call({}), {
    visible_indices: [],
    count: 0,
    total_registered: 0,
    internal_filtered: 0,
    merged_filtered: 0,
  });
  // Truthy non-booleans do not count; only exact true.
  assert.deepEqual(
    call({
      include_internal: 1,
      entry_facts: [{ internal: 1, merged: "yes" }, null, "x"],
    }),
    {
      visible_indices: [0, 1, 2],
      count: 3,
      total_registered: 3,
      internal_filtered: 0,
      merged_filtered: 0,
    },
  );
});

test("space guard and unknown method refuse", () => {
  assert.equal(
    reason({ space_id: "other-space", entry_facts: FACTS }),
    "space_mismatch",
  );
  assert.equal(
    reason({ owner_entries_space_id: "other-space", entry_facts: FACTS }),
    "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchOwnerEntries({
        space_id: "global_legacy",
        method: "bogus",
        params: {},
      }),
    (error: unknown) =>
      (error as { reason: string }).reason === "unknown_method",
  );
  assert.throws(
    () =>
      dispatchOwnerEntries({
        space_id: " ",
        method: "resolve",
        params: {},
      }),
    (error: unknown) =>
      (error as { reason: string }).reason === "space_missing",
  );
});
