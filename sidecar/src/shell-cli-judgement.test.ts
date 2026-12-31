import assert from "node:assert/strict";
import test from "node:test";

import { dispatchShellCli } from "./shell-cli-judgement.ts";

function call(params: Record<string, unknown>, method: string) {
  return dispatchShellCli({ space_id: "global_legacy", method, params });
}

test("execute empty, unknown and call selection", () => {
  assert.deepEqual(call({
    strip_error: null, stripped_empty: true, split_error: null,
    lower_error: null, get_error: null, cmd_present: false,
    cmd_truthy_error: null,
  }, "execute_plan"), { action: "empty" });
  assert.deepEqual(call({
    strip_error: null, stripped_empty: false, split_error: null,
    lower_error: null, get_error: null, cmd_present: false,
    cmd_truthy_error: null,
  }, "execute_plan"), { action: "unknown", record: true });
  assert.deepEqual(call({
    strip_error: null, stripped_empty: false, split_error: null,
    lower_error: null, get_error: null, cmd_present: true,
    cmd_truthy_error: null,
  }, "execute_plan"), { action: "call", record: true });
  assert.deepEqual(call({
    strip_error: "AttributeError", stripped_empty: false,
    split_error: null, lower_error: null, get_error: null,
    cmd_present: false, cmd_truthy_error: null,
  }, "execute_plan"), { action: "raise", source: "strip", record: false });
});

test("help grouping dedupes aliases and sorts", () => {
  const entries = [
    { name_token: 0, name_rank: 1, cat_token: 0, cat_rank: 1 },
    { name_token: 0, name_rank: 1, cat_token: 0, cat_rank: 1 },
    { name_token: 1, name_rank: 0, cat_token: 0, cat_rank: 1 },
    { name_token: 2, name_rank: 2, cat_token: 1, cat_rank: 0 },
  ];
  assert.deepEqual(call({
    args_truthy: false, args_error: null, target_error: null,
    target_match: -1, entries,
  }, "help"), {
    action: "list", total: 3,
    groups: [
      { cat_token: 1, name_tokens: [2] },
      { cat_token: 0, name_tokens: [1, 0] },
    ],
  });
  assert.deepEqual(call({
    args_truthy: true, args_error: null, target_error: null,
    target_match: 2, target_present: true, entries,
  }, "help"), { action: "detail", entry: 2 });
  assert.deepEqual(call({
    args_truthy: true, args_error: null, target_error: null,
    target_match: -1, entries,
  }, "help"), { action: "unknown" });
});

test("history python slice semantics incl limit zero quirk", () => {
  assert.deepEqual(call({
    args_truthy: true, args_error: null,
    limit_value: "0", limit_error: null, history_len: 5,
  }, "history"), { action: "slice", start: 0, count: 5, total: 5 });
  assert.deepEqual(call({
    args_truthy: true, args_error: null,
    limit_value: "2", limit_error: null, history_len: 5,
  }, "history"), { action: "slice", start: 3, count: 2, total: 5 });
  assert.deepEqual(call({
    args_truthy: true, args_error: null,
    limit_value: "-2", limit_error: null, history_len: 5,
  }, "history"), { action: "slice", start: 2, count: 3, total: 5 });
  assert.deepEqual(call({
    args_truthy: false, args_error: null,
    limit_value: null, limit_error: null, history_len: 3,
  }, "history"), { action: "slice", start: 0, count: 3, total: 3 });
  assert.deepEqual(call({
    args_truthy: true, args_error: null,
    limit_value: null, limit_error: "ValueError", history_len: 3,
  }, "history"), { action: "raise", source: "limit" });
});

test("set, unimplemented and handle selection", () => {
  assert.deepEqual(call({ args_len: 1, args_len_error: null }, "set"),
    { action: "usage" });
  assert.deepEqual(call({ args_len: 3, args_len_error: null }, "set"),
    { action: "set" });
  assert.deepEqual(call({
    args_truthy: false, args_error: null,
    first_eq_help: null, first_error: null,
  }, "unimplemented"), { action: "help" });
  assert.deepEqual(call({
    args_truthy: true, args_error: null,
    first_eq_help: false, first_error: null,
  }, "unimplemented"), { action: "not_implemented" });
  assert.deepEqual(call({
    truthy: false, truthy_error: null, eq_start: null,
    eq_exec: null, eq_history: null, eq_help: null,
  }, "handle_plan"), { action: "interactive" });
  assert.deepEqual(call({
    truthy: true, truthy_error: null, eq_start: false,
    eq_exec: false, eq_history: true, eq_help: null,
  }, "handle_plan"), { action: "history" });
  assert.deepEqual(call({
    truthy: true, truthy_error: null, eq_start: false,
    eq_exec: false, eq_history: false, eq_help: false,
  }, "handle_plan"), { action: "unknown" });
  assert.deepEqual(call({ outcome: "ok" }, "handle_outcome"),
    { exit_code: 0, print_kind: "result" });
  assert.deepEqual(call({ outcome: "value_error" }, "handle_outcome"),
    { exit_code: 1, print_kind: "error" });
  assert.deepEqual(call({ outcome: "unknown" }, "handle_outcome"),
    { exit_code: 1, print_kind: "unknown" });
});

test("assemble shapes and space guard", () => {
  assert.deepEqual(call({ kind: "clear" }, "assemble"),
    { shape: "clear" });
  assert.deepEqual(call({
    kind: "status", commands_executed: 3, history_size: 2,
    variables_count: 1, running: true,
  }, "assemble"), {
    shape: "status", commands_executed: 3, history_size: 2,
    variables_count: 1, running: true,
  });
  assert.throws(() => dispatchShellCli({
    space_id: "global_legacy", method: "assemble",
    params: { kind: "clear", space_id: "other" },
  }));
});
