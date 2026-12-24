import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchPidProbe,
} from "./pid-probe-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchPidProbe({
    space_id: "global_legacy", method: "pid_probe", params,
  });
}

test("non-positive and self gates", () => {
  assert.deepEqual(
    call({ phase: "le", is_exact_int: true, pid_text: "0",
           le_result: false, error_source: null }),
    { action: "dead" });
  assert.deepEqual(
    call({ phase: "le", is_exact_int: true, pid_text: "-7",
           le_result: false, error_source: null }),
    { action: "dead" });
  assert.deepEqual(
    call({ phase: "le", is_exact_int: false, pid_text: null,
           le_result: false, error_source: null }),
    { action: "continue" });
  assert.deepEqual(
    call({ phase: "le", is_exact_int: false, pid_text: null,
           le_result: false, error_source: "probe" }),
    { action: "raise", source: "probe" });
  assert.deepEqual(
    call({ phase: "self", both_exact_int: true,
           pid_text: "4242", self_text: "4242",
           eq_result: false, error_source: null }),
    { action: "alive" });
  assert.deepEqual(
    call({ phase: "self", both_exact_int: true,
           pid_text: "4243", self_text: "4242",
           eq_result: false, error_source: null }),
    { action: "continue" });
});

test("platform branch", () => {
  assert.deepEqual(
    call({ phase: "platform", name_is_exact_str: true,
           name_text: "nt", eq_result: false,
           error_source: null }),
    { action: "windows" });
  assert.deepEqual(
    call({ phase: "platform", name_is_exact_str: true,
           name_text: "posix", eq_result: false,
           error_source: null }),
    { action: "posix" });
  assert.deepEqual(
    call({ phase: "platform", name_is_exact_str: false,
           name_text: null, eq_result: true,
           error_source: null }),
    { action: "windows" });
});

test("posix interpretation", () => {
  assert.deepEqual(
    call({ phase: "posix", outcome: "ok",
           is_lookup: false, is_os_error: false,
           error_source: null }),
    { action: "alive" });
  assert.deepEqual(
    call({ phase: "posix", outcome: "error",
           is_lookup: true, is_os_error: true,
           error_source: "probe" }),
    { action: "dead" });
  assert.deepEqual(
    call({ phase: "posix", outcome: "error",
           is_lookup: false, is_os_error: true,
           error_source: "probe" }),
    { action: "alive" });
  assert.deepEqual(
    call({ phase: "posix", outcome: "error",
           is_lookup: false, is_os_error: false,
           error_source: "probe" }),
    { action: "raise", source: "probe" });
});

test("windows interpretation", () => {
  assert.deepEqual(
    call({ phase: "windows", outcome: "exception",
           value_is_exact_int: false, value_text: null,
           cmp_result: false }),
    { action: "alive_log" });
  assert.deepEqual(
    call({ phase: "windows", outcome: "no_handle",
           value_is_exact_int: true, value_text: "87",
           cmp_result: false }),
    { action: "dead" });
  assert.deepEqual(
    call({ phase: "windows", outcome: "no_handle",
           value_is_exact_int: true, value_text: "5",
           cmp_result: false }),
    { action: "alive" });
  assert.deepEqual(
    call({ phase: "windows", outcome: "exit_query_failed",
           value_is_exact_int: false, value_text: null,
           cmp_result: false }),
    { action: "alive" });
  assert.deepEqual(
    call({ phase: "windows", outcome: "exit_code",
           value_is_exact_int: true, value_text: "259",
           cmp_result: false }),
    { action: "alive" });
  assert.deepEqual(
    call({ phase: "windows", outcome: "exit_code",
           value_is_exact_int: true, value_text: "0",
           cmp_result: false }),
    { action: "dead" });
});
