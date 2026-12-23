import assert from "node:assert/strict";
import test from "node:test";

import {
  FileToolCoreError,
  dispatchFileTool,
} from "./file-tool-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchFileTool({
    space_id: "global_legacy",
    method: "file_tool_judgement",
    params,
  });
}

const intFact = (value: string) => ({ kind: "int", value });
const floatFact = (bits: string) => ({ kind: "float", bits });

test("resolve gate: escape only for ValueError probe failure", () => {
  assert.deepEqual(call({ phase: "resolve_gate" }), { action: "proceed" });
  assert.deepEqual(
    call({
      phase: "resolve_gate",
      error_source: "relative_to",
      is_value_error: true,
    }),
    { action: "escape" },
  );
  assert.deepEqual(
    call({
      phase: "resolve_gate",
      error_source: "relative_to",
      is_value_error: false,
    }),
    { action: "raise", source: "relative_to" },
  );
});

test("dispatch: old elif order, first match wins, else unknown", () => {
  const ops = ["read", "write", "append", "list", "exists", "delete"];
  ops.forEach((op, index) => {
    const eq = ops.map((_, i) => i === index);
    assert.deepEqual(call({ phase: "dispatch", eq }), { action: op });
  });
  assert.deepEqual(
    call({ phase: "dispatch", eq: [false, true, true] }),
    { action: "write" },
  );
  assert.deepEqual(call({ phase: "dispatch", eq: [] }), {
    action: "unknown",
  });
  assert.deepEqual(
    call({ phase: "dispatch", error_source: "eq_1", eq: [true] }),
    { action: "raise", source: "eq_1" },
  );
});

test("read gate: is-file first, strict greater, exact numerics", () => {
  assert.deepEqual(
    call({
      phase: "read_gate",
      is_file: false,
      size: intFact("999"),
      max_size: intFact("1"),
    }),
    { action: "not_found" },
  );
  assert.deepEqual(
    call({
      phase: "read_gate",
      is_file: true,
      size: intFact("100"),
      max_size: intFact("100"),
    }),
    { action: "proceed" },
  );
  assert.deepEqual(
    call({
      phase: "read_gate",
      is_file: true,
      size: intFact("101"),
      max_size: intFact("100"),
    }),
    { action: "too_big" },
  );
  // Huge int vs float: 2**70 + 1 > float(2**70) exactly.
  assert.deepEqual(
    call({
      phase: "read_gate",
      is_file: true,
      size: intFact("1180591620717411303425"),
      max_size: floatFact("4450000000000000"),
    }),
    { action: "too_big" },
  );
  // NaN max_size: Python comparison is False, read proceeds.
  assert.deepEqual(
    call({
      phase: "read_gate",
      is_file: true,
      size: intFact("999"),
      max_size: floatFact("7ff8000000000000"),
    }),
    { action: "proceed" },
  );
  // +inf size over finite max; -0.0 max under positive size.
  assert.deepEqual(
    call({
      phase: "read_gate",
      is_file: true,
      size: floatFact("7ff0000000000000"),
      max_size: intFact("1"),
    }),
    { action: "too_big" },
  );
  assert.deepEqual(
    call({
      phase: "read_gate",
      is_file: true,
      size: intFact("1"),
      max_size: floatFact("8000000000000000"),
    }),
    { action: "too_big" },
  );
  // Non-standard operands: local comparison fact decides.
  assert.deepEqual(
    call({ phase: "read_gate", is_file: true, over_local: true }),
    { action: "too_big" },
  );
  assert.deepEqual(
    call({
      phase: "read_gate",
      is_file: true,
      error_source: "compare",
      over_local: true,
    }),
    { action: "raise", source: "compare" },
  );
});

test("write outcome and list gate error selection", () => {
  assert.deepEqual(call({ phase: "write_outcome", ok: true }), {
    action: "proceed",
  });
  assert.deepEqual(call({ phase: "write_outcome", ok: false }), {
    action: "timeout",
  });
  assert.deepEqual(
    call({ phase: "write_outcome", error_source: "outcome_ok" }),
    { action: "raise", source: "outcome_ok" },
  );
  assert.deepEqual(
    call({ phase: "list_gate", exists: false, is_dir: false }),
    { action: "not_found" },
  );
  assert.deepEqual(
    call({ phase: "list_gate", exists: true, is_dir: false }),
    { action: "not_dir" },
  );
  assert.deepEqual(
    call({ phase: "list_gate", exists: true, is_dir: true }),
    { action: "proceed" },
  );
});

test("list entries, exists triple probe, delete gates", () => {
  assert.deepEqual(
    call({
      phase: "list_entries",
      entries: [
        { is_dir: true, is_file: false },
        { is_dir: false, is_file: true },
        { is_dir: true, is_file: true },
        { is_dir: false, is_file: false },
      ],
    }),
    {
      action: "entries",
      forms: [
        { type: "directory", has_size: false },
        { type: "file", has_size: true },
        { type: "directory", has_size: true },
        { type: "file", has_size: false },
      ],
    },
  );
  assert.deepEqual(
    call({
      phase: "exists_gate",
      file_probe: false,
      dir_probe: true,
    }),
    { action: "exists", file_form: false, dir_form: true },
  );
  assert.deepEqual(call({ phase: "delete_gate", exists: false }), {
    action: "missing",
  });
  assert.deepEqual(
    call({ phase: "delete_gate", exists: true, is_file: true }),
    { action: "unlink" },
  );
  assert.deepEqual(
    call({
      phase: "delete_gate",
      exists: true,
      is_file: false,
      is_dir: true,
      empty: true,
    }),
    { action: "rmdir" },
  );
  assert.deepEqual(
    call({
      phase: "delete_gate",
      exists: true,
      is_file: false,
      is_dir: true,
      empty: false,
    }),
    { action: "non_empty" },
  );
  assert.deepEqual(
    call({
      phase: "delete_gate",
      exists: true,
      is_file: false,
      is_dir: false,
    }),
    { action: "noop_deleted" },
  );
});

test("space guard, unknown method and phase refuse", () => {
  assert.throws(
    () =>
      dispatchFileTool({
        space_id: "",
        method: "file_tool_judgement",
        params: { phase: "dispatch" },
      }),
    (error: unknown) =>
      error instanceof FileToolCoreError &&
      error.reason === "space_missing",
  );
  assert.throws(
    () => call({ phase: "dispatch", file_tool_space_id: "other" }),
    (error: unknown) =>
      error instanceof FileToolCoreError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchFileTool({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    (error: unknown) =>
      error instanceof FileToolCoreError &&
      error.reason === "unknown_method",
  );
  assert.throws(
    () => call({ phase: "nope" }),
    (error: unknown) =>
      error instanceof FileToolCoreError && error.reason === "bad_phase",
  );
});
