import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchMemoryCli,
  MemoryCliCoreError,
} from "./memory-cli-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchMemoryCli({
    space_id: "global_legacy",
    method: "memory_cli",
    params,
  });
}

function entry(over: Record<string, unknown> = {}) {
  return {
    type_eq: false, category_eq: false,
    content_match: false, tag_match: false,
    importance: 0.5, importance_int: false, created_rank: 0, content_len: 5,
    type_code: 0, category_code: 0, access_count: 0,
    ...over,
  };
}

test("add and exists gates", () => {
  assert.deepEqual(
    call({
      phase: "add", type_valid: true,
      tags_truthy: false, metadata_truthy: true,
    }),
    { action: "create", use_tags: false, use_metadata: true });
  assert.deepEqual(
    call({
      phase: "add", type_valid: false,
      tags_truthy: true, metadata_truthy: true,
    }),
    { action: "raise_type" });
  assert.deepEqual(
    call({ phase: "exists", exists: false }), { found: false });
});

test("search order, slicing and total quirk", () => {
  const entries = [
    entry({ content_match: true, importance: 0.9 }),
    entry({ content_match: true, importance: 0.9 }),
    entry({ tag_match: true, importance: 0.1 }),
    entry({ content_match: false, importance: 1 }),
  ];
  assert.deepEqual(
    call({
      phase: "search", has_type_filter: false,
      has_category_filter: false, limit_is_int: true,
      limit: 2, entries,
    }),
    { action: "ok", order: [0, 1], total: 2 });
  assert.deepEqual(
    call({
      phase: "search", has_type_filter: false,
      has_category_filter: false, limit_is_int: true,
      limit: -1, entries,
    }),
    { action: "ok", order: [0, 1], total: 2 });
});

test("list order, pagination and truncation", () => {
  const entries = [
    entry({ created_rank: 1, content_len: 81 }),
    entry({ created_rank: 2, content_len: 80 }),
    entry({ created_rank: 2, content_len: 3 }),
  ];
  assert.deepEqual(
    call({
      phase: "list", has_type_filter: false,
      has_category_filter: false, limit_is_int: true,
      offset_is_int: true, limit: 2, offset: 1, entries,
    }),
    {
      action: "ok", total: 3, order: [2, 0],
      cut_down: [false, true],
    });
});

test("stats and select", () => {
  const entries = [
    entry({ type_code: 1, category_code: 0, access_count: 2, importance: 1 }),
    entry({ type_code: 0, category_code: 0, access_count: 1, importance: 0 }),
    entry({ type_code: 1, category_code: 1, access_count: 0, importance: 0.5 }),
  ];
  assert.deepEqual(
    call({ phase: "stats", entries }),
    {
      total: 3,
      by_type: [{ code: 1, count: 2 }, { code: 0, count: 1 }],
      by_category: [{ code: 0, count: 2 }, { code: 1, count: 1 }],
      total_accesses: 3, avg_importance: 0.5,
    });
  assert.deepEqual(
    call({
      phase: "select", has_type_filter: true,
      has_category_filter: false,
      entries: [
        entry({ type_eq: true }), entry({}),
        entry({ type_eq: true }),
      ],
    }),
    { order: [0, 2], count: 2 });
});

test("import skip, defaults and partial raise", () => {
  const item = (over: Record<string, unknown> = {}) => ({
    has_id: true, id_code: 9, type_valid: true,
    importance_ok: true, has_content: true,
    has_category: false, has_tags: false,
    has_created_at: false, has_access_count: false,
    has_metadata: false, ...over,
  });
  const out = call({
    phase: "import", existing_id_codes: [1],
    items: [
      item({ id_code: 1 }),
      item({ id_code: 2 }),
      item({ id_code: 2 }),
      item({ id_code: 3, type_valid: false }),
      item({ id_code: 4 }),
    ],
  }) as { plan: { action: string }[]; imported: number;
    skipped: number; error_index: number };
  assert.deepEqual(
    out.plan.map((step) => step.action),
    ["skip", "import", "skip", "raise_type"]);
  assert.equal(out.imported, 1);
  assert.equal(out.skipped, 2);
  assert.equal(out.error_index, 3);
});

test("space mismatch and bad facts refuse", () => {
  assert.throws(
    () => call({
      phase: "exists", exists: true,
      memory_cli_space_id: "other-space",
    }),
    MemoryCliCoreError);
  assert.throws(
    () => call({ phase: "exists", exists: "yes" }),
    MemoryCliCoreError);
  assert.throws(
    () => dispatchMemoryCli({
      space_id: "", method: "memory_cli",
      params: { phase: "exists", exists: true },
    }),
    MemoryCliCoreError);
});
