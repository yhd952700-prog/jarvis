import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchDatedArchive,
} from "./dated-archive-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchDatedArchive({
    space_id: "global_legacy", method: "dated_archive", params,
  });
}

test("init precedence and refusal", () => {
  assert.deepEqual(
    call({ phase: "init", root_present: true,
           default_present: true }),
    { action: "use_root" });
  assert.deepEqual(
    call({ phase: "init", root_present: false,
           default_present: true }),
    { action: "use_default" });
  assert.deepEqual(
    call({ phase: "init", root_present: false,
           default_present: false }),
    { action: "refuse_missing" });
});

test("existence gates", () => {
  assert.deepEqual(
    call({ phase: "load", exists: false }),
    { action: "return_none" });
  assert.deepEqual(
    call({ phase: "load", exists: true }),
    { action: "read_text" });
  assert.deepEqual(
    call({ phase: "list_runs", exists: false }),
    { action: "return_empty" });
  assert.deepEqual(
    call({ phase: "list_dates", exists: null,
           error_source: "list_dates_probe" }),
    { action: "raise", source: "list_dates_probe" });
});

test("selection gates", () => {
  assert.deepEqual(
    call({ phase: "select_dates", rows: [
      { is_file: true }, { is_file: false },
      { is_file: true }] }),
    { action: "selected", indices: [0, 2] });
  assert.deepEqual(
    call({ phase: "select_runs", rows: [
      { blank: true },
      { blank: false, parse_ok: true },
      { blank: false, parse_ok: false, error_kind: "json" },
      { blank: false, parse_ok: true }] }),
    { action: "selected", indices: [1, 3] });
  assert.deepEqual(
    call({ phase: "select_runs", rows: [
      { blank: false, parse_ok: false,
        error_kind: "other", row_source: "run_line_0" }] }),
    { action: "raise", source: "run_line_0" });
});

test("limit slice legacy semantics", () => {
  assert.deepEqual(
    call({ phase: "limit", count: 3, neg: "-2",
           neg_kind: "int" }),
    { action: "slice", start: 1 });
  assert.deepEqual(
    call({ phase: "limit", count: 3, neg: "0",
           neg_kind: "int" }),
    { action: "slice", start: 0 });
  assert.deepEqual(
    call({ phase: "limit", count: 3, neg: "1",
           neg_kind: "int" }),
    { action: "slice", start: 1 });
  assert.deepEqual(
    call({ phase: "limit", count: 3,
           neg: "-99999999999999999999", neg_kind: "int" }),
    { action: "slice", start: 0 });
  assert.deepEqual(
    call({ phase: "limit", count: 3, neg: "0",
           neg_kind: "bad" }),
    { action: "raise_slice" });
});

test("space guard and unknown phase fail closed", () => {
  assert.throws(
    () => dispatchDatedArchive({
      space_id: "global_legacy", method: "dated_archive",
      params: { phase: "save", space_id: "space-b" },
    }), /does not match/);
  assert.throws(
    () => call({ phase: "nope" }),
    /unknown dated archive phase/);
  assert.throws(
    () => call({ phase: "init", root_present: "yes",
                 default_present: false }),
    /not boolean/);
});
