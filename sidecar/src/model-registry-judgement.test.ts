// Model registry judgement core tests
// (dual292 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  ModelRegistryCoreError,
  dispatchModelRegistry,
} from "./model-registry-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchModelRegistry({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

function reason(method: string, params: Record<string, unknown>) {
  try {
    judge(method, params);
  } catch (error) {
    assert.ok(error instanceof ModelRegistryCoreError);
    return (error as ModelRegistryCoreError).reason;
  }
  throw new Error("expected refusal");
}

function finite(value: number) {
  return { kind: "finite", value };
}

test("select_index keeps index order, drops stale", () => {
  assert.deepEqual(judge("select_index", {
    present: [true, false, true, true],
  }).selected, [0, 2, 3]);
  assert.deepEqual(judge("select_index", {
    present: [],
  }).selected, []);
});

test("find_capability name and inclusive bounds", () => {
  const entries = [
    { supports: [true, false, false, false, false],
      context: finite(8000) },
    { supports: [false, false, false, true, false],
      context: finite(2000) },
    { supports: [true, false, false, true, false],
      context: finite(4000) },
  ];
  const streaming = [true, false, false, false, false];
  assert.deepEqual(judge("find_capability", {
    matches: streaming, entries, min: null, max: null,
  }).selected, [0, 2]);
  assert.deepEqual(judge("find_capability", {
    matches: streaming, entries,
    min: finite(8000), max: finite(8000),
  }).selected, [0]);
  assert.deepEqual(judge("find_capability", {
    matches: [false, false, false, false, false],
    entries, min: null, max: null,
  }).selected, []);
  assert.deepEqual(judge("find_capability", {
    matches: streaming, entries,
    min: { kind: "nan" }, max: null,
  }).selected, [0, 2]);
});

test("find_capability compare error replay index", () => {
  const verdict = judge("find_capability", {
    matches: [true, false, false, false, false],
    entries: [
      { supports: [true, false, false, false, false],
        context: { kind: "other" },
        min_cmp: { lt: false, error: true },
        max_cmp: null },
    ],
    min: finite(1), max: null,
  });
  assert.equal(verdict.compare_error_index, 0);
});

function item(
  providerToken: number | null,
  statusToken: number | null,
  itemError = false,
) {
  return {
    provider_token: providerToken,
    provider_truthy: providerToken !== null,
    status_token: statusToken,
    status_truthy: statusToken !== null,
    item_error: itemError,
  };
}

test("merge order deleted overwrite grouping", () => {
  const verdict = judge("merge", {
    disk_mode: "dict",
    disk: [
      { id_token: 0, item_index: 0, included: true },
      { id_token: 1, item_index: 1, included: true },
      { id_token: 2, item_index: 2, included: true },
    ],
    deleted: [2],
    memory: [
      { id_token: 1, item_index: 3, included: true },
      { id_token: 3, item_index: 4, included: true },
    ],
    items: [
      item(0, 1), item(2, 3), item(0, 1),
      item(4, 1), item(4, 5),
    ],
  });
  assert.deepEqual(verdict.merged, [
    { id_token: 0, item_index: 0 },
    { id_token: 1, item_index: 3 },
    { id_token: 3, item_index: 4 },
  ]);
  assert.deepEqual(verdict.by_provider, [
    { token: 0, ids: [0] },
    { token: 4, ids: [1, 3] },
  ]);
  assert.deepEqual(verdict.by_status, [
    { token: 1, ids: [0, 1] },
    { token: 5, ids: [3] },
  ]);
  assert.equal(verdict.group_error_item, -1);
});

test("merge legacy list filter and group error", () => {
  const verdict = judge("merge", {
    disk_mode: "list",
    disk: [
      { id_token: 0, item_index: 0, included: false },
      { id_token: 1, item_index: 1, included: true },
    ],
    deleted: [],
    memory: [],
    items: [item(null, null), item(0, 1, true)],
  });
  assert.deepEqual(verdict.merged, [
    { id_token: 1, item_index: 1 },
  ]);
  assert.equal(verdict.group_error_item, 1);
});

test("space mismatch and unknown method refused", () => {
  assert.equal(reason("select_index", {
    present: [], space_id: "other",
  }), "space_mismatch");
  assert.equal(reason("nope", {}), "unknown_method");
  assert.equal(reason("select_index", {
    present: [1],
  }), "bad_facts");
});
