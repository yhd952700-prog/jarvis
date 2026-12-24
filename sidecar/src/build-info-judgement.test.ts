import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchBuildInfo,
} from "./build-info-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchBuildInfo({
    space_id: "global_legacy", method: "build_info", params,
  });
}

test("file override and payload gates", () => {
  assert.deepEqual(
    call({ phase: "file_override", override_truthy: true,
           error_source: null }),
    { action: "use_override" });
  assert.deepEqual(
    call({ phase: "file_override", override_truthy: false,
           error_source: null }),
    { action: "use_default" });
  assert.deepEqual(
    call({ phase: "file_payload", is_swallowed_error: true,
           payload_is_dict: false, error_source: "payload_probe" }),
    { action: "none" });
  assert.deepEqual(
    call({ phase: "file_payload", is_swallowed_error: false,
           payload_is_dict: false, error_source: "payload_probe" }),
    { action: "raise", source: "payload_probe" });
  assert.deepEqual(
    call({ phase: "file_payload", is_swallowed_error: false,
           payload_is_dict: false, error_source: null }),
    { action: "none" });
  assert.deepEqual(
    call({ phase: "file_payload", is_swallowed_error: false,
           payload_is_dict: true, error_source: null }),
    { action: "fields" });
});

test("presence gates staged commit then build_time", () => {
  assert.deepEqual(
    call({ phase: "file_fields_commit", commit_truthy: true,
           error_source: null }),
    { action: "accept" });
  assert.deepEqual(
    call({ phase: "env_main_commit", commit_truthy: false,
           error_source: null }),
    { action: "check_build_time" });
  assert.deepEqual(
    call({ phase: "env_main_build_time", build_time_truthy: true,
           error_source: null }),
    { action: "accept" });
  assert.deepEqual(
    call({ phase: "file_fields_build_time", build_time_truthy: false,
           error_source: null }),
    { action: "none" });
});

test("git branch and log validation", () => {
  assert.deepEqual(
    call({ phase: "git_branch_file", is_swallowed_error: false,
           is_file: true, error_source: null }),
    { action: "git_file" });
  assert.deepEqual(
    call({ phase: "gitdir_text", is_swallowed_error: false,
           startswith_gitdir: false, error_source: null }),
    { action: "none" });
  assert.deepEqual(
    call({ phase: "git_head", is_swallowed_error: true,
           startswith_ref: false, error_source: "git_head_probe" }),
    { action: "none" });
  assert.deepEqual(
    call({ phase: "git_no_git", no_git_equals: true,
           error_source: null }),
    { action: "none" });
  assert.deepEqual(
    call({ phase: "git_parts", parts_len_is_two: false,
           error_source: null }),
    { action: "none" });
  assert.deepEqual(
    call({ phase: "git_commit_len", commit_len_is_40: true,
           error_source: null }),
    { action: "hex" });
  assert.deepEqual(
    call({ phase: "git_hex", is_swallowed_error: true,
           error_source: "hex_probe" }),
    { action: "none" });
  assert.deepEqual(
    call({ phase: "git_hex", is_swallowed_error: false,
           error_source: null }),
    { action: "accept" });
});

test("cache select mismatch and line", () => {
  assert.deepEqual(
    call({ phase: "cache", cache_present: true,
           refresh_truthy: false, error_source: null }),
    { action: "cached" });
  assert.deepEqual(
    call({ phase: "cache", cache_present: true,
           refresh_truthy: true, error_source: null }),
    { action: "compute" });
  assert.deepEqual(
    call({ phase: "select_env", result_truthy: false,
           error_source: null }),
    { action: "next" });
  assert.deepEqual(
    call({ phase: "mismatch_truthy", stamped_truthy: false,
           error_source: null }),
    { action: "none" });
  assert.deepEqual(
    call({ phase: "mismatch_compare", stamped_ne_app: true,
           error_source: null }),
    { action: "mismatch" });
  assert.deepEqual(
    call({ phase: "line_field", value_truthy: false,
           error_source: null }),
    { action: "use_unknown" });
});
