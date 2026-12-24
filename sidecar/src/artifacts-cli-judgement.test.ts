import assert from "node:assert/strict";
import test from "node:test";

import { dispatchArtifactsCli } from "./artifacts-cli-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchArtifactsCli({
    space_id: "global_legacy", method: "cli", params,
  });
}

test("fmt and workspace gates", () => {
  assert.deepEqual(
    call({ phase: "fmt_bytes", is_none: true, outcome: null }),
    { action: "dash" });
  assert.deepEqual(
    call({ phase: "fmt_bytes", is_none: false, outcome: "byte_error" }),
    { action: "dash" });
  assert.deepEqual(
    call({ phase: "fmt_bytes", is_none: false, outcome: "ok" }),
    { action: "value" });
  assert.deepEqual(
    call({ phase: "resolve_workspace", is_dir: false }),
    { action: "raise_workspace" });
});

test("by-key and output branches", () => {
  assert.equal(
    call({ phase: "by_key_kind", kind: "goal" }).lookup,
    "artifacts_for_goal");
  assert.deepEqual(
    call({ phase: "by_key_lookup", all_versions: false }),
    { action: "lookup", latest_only: true });
  assert.deepEqual(
    call({ phase: "by_key_output", as_json: false, count: 0 }),
    { action: "empty" });
  assert.deepEqual(
    call({ phase: "file_output", as_json: false, count: 3,
           history: false, executions_count: 0 }),
    { action: "table", history_count: 1, executions_branch: false });
  assert.deepEqual(
    call({ phase: "usage_output", as_json: false,
           directories_count: 0, largest_count: 0 }),
    { action: "no_directories" });
  assert.deepEqual(
    call({ phase: "cleanup_output", as_json: false, count: 0,
           journal_present: false }),
    { action: "empty", journal_note: true });
});

test("main dispatch and outcome", () => {
  assert.deepEqual(
    call({ phase: "main_db", exists: false }),
    { action: "missing" });
  assert.deepEqual(
    call({ phase: "main_open", outcome: "database_error" }),
    { action: "return_one" });
  assert.deepEqual(
    call({ phase: "main_dispatch", eq_execution: false, eq_file: false,
           eq_goal: true, eq_usage: false, eq_cleanup: false }),
    { action: "handler", handler: "goal" });
  assert.deepEqual(
    call({ phase: "main_dispatch", eq_execution: false, eq_file: false,
           eq_goal: false, eq_usage: false, eq_cleanup: false }),
    { action: "return_two" });
  assert.deepEqual(
    call({ phase: "main_outcome", has_exc: true, is_value: true,
           is_database: false, is_sidecar: false }),
    { action: "return_two" });
});

test("probe errors and space guard", () => {
  assert.deepEqual(
    call({ phase: "main_db", exists: false, error_source: "exists" }),
    { action: "raise", source: "exists" });
  assert.throws(
    () => dispatchArtifactsCli({
      space_id: "global_legacy", method: "cli",
      params: { phase: "main_db", exists: true, space_id: "other" },
    }),
    /payload space does not match/);
});
