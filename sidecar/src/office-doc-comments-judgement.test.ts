import assert from "node:assert/strict";
import test from "node:test";

import {
  OfficeDocCommentsCoreError,
  dispatchOfficeDocComments,
} from "./office-doc-comments-judgement.ts";

// Facts mirror the Python adapter: probe outcomes,
// text lengths and integer-gate facts only. Space,
// doc, author, body and quote text never cross.
function add(params: Record<string, unknown>) {
  return dispatchOfficeDocComments({
    space_id: "sp1",
    method: "add",
    params,
  });
}

test("space gate refuses invalid claims", () => {
  assert.deepEqual(
    add({ phase: "space", space_kind: "blank", error_source: null }),
    { action: "refuse_space" },
  );
  assert.deepEqual(
    add({ phase: "space", space_kind: "ok", error_source: "space_probe" }),
    { action: "raise", source: "space_probe" },
  );
  assert.deepEqual(
    add({ phase: "space", space_kind: "ok", error_source: null }),
    { action: "proceed" },
  );
});

test("text gates own the per-field limits", () => {
  const text = (field: string, empty: boolean, length: number | null) =>
    add({
      phase: "text", field, empty, length, error_source: null,
    });
  assert.deepEqual(text("doc_id", true, null),
    { action: "refuse_text_empty" });
  assert.deepEqual(text("doc_id", false, 200), { action: "proceed" });
  assert.deepEqual(text("doc_id", false, 201),
    { action: "refuse_text_long", limit: 200 });
  assert.deepEqual(text("author", false, 101),
    { action: "refuse_text_long", limit: 100 });
  assert.deepEqual(text("body", false, 4000), { action: "proceed" });
  assert.deepEqual(text("body", false, 4001),
    { action: "refuse_text_long", limit: 4000 });
  assert.deepEqual(text("anchor.quote", false, 501),
    { action: "refuse_text_long", limit: 500 });
  assert.deepEqual(text("resolved_by", false, 100),
    { action: "proceed" });
  assert.throws(() => text("nope", false, 1),
    OfficeDocCommentsCoreError);
});

test("anchor kind and page gates", () => {
  assert.deepEqual(
    add({
      phase: "anchor_kind", is_none: true, is_dict: false,
      error_source: null,
    }),
    { action: "anchor_empty" },
  );
  assert.deepEqual(
    add({
      phase: "anchor_kind", is_none: false, is_dict: false,
      error_source: null,
    }),
    { action: "refuse_anchor_object" },
  );
  const page = (facts: Record<string, unknown>) => add({
    phase: "anchor_page", error_source: null, ...facts,
  });
  assert.deepEqual(
    page({ present: false, is_int: null, is_bool: null, below_min: null }),
    { action: "proceed" },
  );
  assert.deepEqual(
    page({ present: true, is_int: true, is_bool: false, below_min: false }),
    { action: "proceed" },
  );
  assert.deepEqual(
    page({ present: true, is_int: true, is_bool: true, below_min: null }),
    { action: "refuse_page" },
  );
  assert.deepEqual(
    page({ present: true, is_int: false, is_bool: false, below_min: null }),
    { action: "refuse_page" },
  );
  assert.deepEqual(
    page({ present: true, is_int: true, is_bool: false, below_min: true }),
    { action: "refuse_page" },
  );
});

test("anchor offset and order gates", () => {
  const offset = (key: string, facts: Record<string, unknown>) => add({
    phase: "anchor_offset", key, error_source: null, ...facts,
  });
  assert.deepEqual(
    offset("start_offset", {
      present: true, is_int: true, is_bool: false, below_zero: false,
    }),
    { action: "proceed" },
  );
  assert.deepEqual(
    offset("end_offset", {
      present: true, is_int: true, is_bool: false, below_zero: true,
    }),
    { action: "refuse_offset" },
  );
  assert.deepEqual(
    add({
      phase: "anchor_order", both_present: true, lt: true,
      error_source: null,
    }),
    { action: "refuse_offset_order" },
  );
  assert.deepEqual(
    add({
      phase: "anchor_order", both_present: true, lt: false,
      error_source: null,
    }),
    { action: "proceed" },
  );
  assert.deepEqual(
    add({
      phase: "anchor_quote_fetch", present: true, error_source: null,
    }),
    { action: "quote_present" },
  );
  assert.deepEqual(
    add({
      phase: "anchor_quote_fetch", present: false, error_source: null,
    }),
    { action: "quote_absent" },
  );
});

test("parent, list and row outcome gates", () => {
  assert.deepEqual(
    add({ phase: "parent", truthy: true, error_source: null }),
    { action: "check_parent" },
  );
  assert.deepEqual(
    add({ phase: "parent", truthy: false, error_source: null }),
    { action: "skip_parent" },
  );
  assert.deepEqual(
    add({ phase: "parent_row", found: false, error_source: null }),
    { action: "refuse_parent_missing" },
  );
  assert.deepEqual(
    dispatchOfficeDocComments({
      space_id: "sp1", method: "list",
      params: {
        phase: "include_resolved", truthy: false, error_source: null,
      },
    }),
    { action: "only_open" },
  );
  assert.deepEqual(
    dispatchOfficeDocComments({
      space_id: "sp1", method: "list",
      params: {
        phase: "include_resolved", truthy: true, error_source: null,
      },
    }),
    { action: "include_all" },
  );
  assert.deepEqual(
    dispatchOfficeDocComments({
      space_id: "sp1", method: "get",
      params: { phase: "row_present", present: false, error_source: null },
    }),
    { action: "missing" },
  );
  assert.deepEqual(
    dispatchOfficeDocComments({
      space_id: "sp1", method: "delete",
      params: { phase: "rowcount", count: 0, error_source: null },
    }),
    { action: "unchanged" },
  );
  assert.deepEqual(
    dispatchOfficeDocComments({
      space_id: "sp1", method: "resolve",
      params: { phase: "rowcount", count: 2, error_source: null },
    }),
    { action: "changed" },
  );
});

test("probe errors raise and cross-space refused", () => {
  assert.deepEqual(
    add({ phase: "anchor_offsets_fetch", error_source: "anchor_probe" }),
    { action: "raise", source: "anchor_probe" },
  );
  assert.throws(
    () => dispatchOfficeDocComments({
      space_id: "sp1",
      method: "add",
      params: {
        phase: "space", space_kind: "ok", error_source: null,
        office_doc_comments_space_id: "sp2",
      },
    }),
    OfficeDocCommentsCoreError,
  );
  assert.throws(
    () => dispatchOfficeDocComments({
      space_id: "sp1", method: "nope", params: {},
    }),
    OfficeDocCommentsCoreError,
  );
});
