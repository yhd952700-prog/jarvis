import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchPathRewrite,
  PathRewriteCoreError,
} from "./path-rewrite-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchPathRewrite({
    space_id: "global_legacy",
    method: "path_rewrite",
    params,
  });
}

test("rewrite_text empty and parse gates", () => {
  const tree = ["s", true, true];
  for (const params of [
    { old_len: 0, new_len: 3, raw_len: 9, parse_ok: true, parse_error_kind: "none", tree },
    { old_len: 3, new_len: 0, raw_len: 9, parse_ok: true, parse_error_kind: "none", tree },
    { old_len: 3, new_len: 3, raw_len: 0, parse_ok: true, parse_error_kind: "none", tree },
    { old_len: 3, new_len: 3, raw_len: 9, parse_ok: false, parse_error_kind: "value", tree: null },
  ]) {
    assert.deepEqual(
      call({ phase: "rewrite_text", ...params }),
      { action: "unchanged", count: 0 });
  }
});

test("rewrite_text prefix and boundary both required", () => {
  assert.deepEqual(
    call({
      phase: "rewrite_text", old_len: 5, new_len: 5,
      raw_len: 40, parse_ok: true, parse_error_kind: "none",
      tree: ["d", [
        ["s", true, true],
        ["s", true, false],
        ["s", false, true],
        ["l", [["s", true, true], ["o"]]],
      ]],
    }),
    { action: "rewrite", count: 2, tree: [true, false, false, [true, false]] });
  assert.deepEqual(
    call({
      phase: "rewrite_text", old_len: 5, new_len: 5,
      raw_len: 12, parse_ok: true, parse_error_kind: "none", tree: ["s", true, false],
    }),
    { action: "unchanged", count: 0 });
});

test("column and rows gates", () => {
  assert.deepEqual(
    call({ phase: "column_gate", old_len: 0, new_len: 3 }),
    { proceed: false });
  assert.deepEqual(
    call({ phase: "column_gate", old_len: 3, new_len: 3 }),
    { proceed: true });
  assert.deepEqual(
    call({
      phase: "rows_gate",
      is_str: [true, true, false, true],
      probe_hits: [
        [false, true, false],
        [false, false, false],
        [true, true, true],
        [true, false, false],
      ],
    }),
    { attempt: [true, false, false, true] });
});

test("space mismatch and bad facts refuse", () => {
  assert.throws(
    () => call({
      phase: "column_gate", old_len: 1, new_len: 1,
      path_rewrite_space_id: "other-space",
    }),
    PathRewriteCoreError);
  assert.throws(
    () => call({ phase: "rows_gate", is_str: [true], probe_hits: [] }),
    PathRewriteCoreError);
  assert.throws(
    () => dispatchPathRewrite({
      space_id: "", method: "path_rewrite",
      params: { phase: "column_gate", old_len: 1, new_len: 1 },
    }),
    PathRewriteCoreError);
});
