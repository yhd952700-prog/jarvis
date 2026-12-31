import assert from "node:assert/strict";
import test from "node:test";
import {
  dispatchResumableUpload,
} from "./resumable-upload-judgement.ts";

function call(params: Record<string, unknown>, space = "space-a") {
  return dispatchResumableUpload({
    space_id: space, method: "resumable_upload", params,
  });
}

const createOk = {
  phase: "create", space_truthy: true,
  total_is_int: true, total_is_bool: false,
  total_lt_zero: false, total_gt_max: false,
  filename_truthy: true, filename_has_slash: false,
  filename_has_backslash: false, filename_is_dot: false,
};

test("create gates refuse in legacy order", () => {
  assert.equal(call(
    { phase: "create", space_truthy: false },
    "global_legacy",
  ).action, "refuse_space");
  assert.equal(call({
    ...createOk, total_is_int: false, total_is_bool: null,
    total_lt_zero: null, total_gt_max: null,
    filename_truthy: null, filename_has_slash: null,
    filename_has_backslash: null, filename_is_dot: null,
  }).action, "refuse_total");
  assert.equal(call({
    ...createOk, total_is_bool: true, total_lt_zero: null,
    total_gt_max: null, filename_truthy: null,
    filename_has_slash: null, filename_has_backslash: null,
    filename_is_dot: null,
  }).action, "refuse_total");
  assert.equal(call({
    ...createOk, total_lt_zero: true, total_gt_max: null,
    filename_truthy: null, filename_has_slash: null,
    filename_has_backslash: null, filename_is_dot: null,
  }).action, "refuse_total");
  assert.equal(call({
    ...createOk, total_gt_max: true, filename_truthy: null,
    filename_has_slash: null, filename_has_backslash: null,
    filename_is_dot: null,
  }).action, "refuse_total");
  assert.equal(call({
    ...createOk, filename_has_slash: true,
    filename_has_backslash: null, filename_is_dot: null,
  }).action, "refuse_filename");
  assert.equal(call({
    ...createOk, filename_is_dot: true,
  }).action, "refuse_filename");
  assert.equal(call(createOk).action, "create_ok");
});

const appendOk = {
  phase: "append", session_found: true,
  space_mismatch: false, already_complete: false,
  offset_mismatch: false, offset_text: "2",
  total_text: "5", chunk_length_text: "3",
  exceeds_total: false,
};

test("append gates and exceeds arithmetic", () => {
  assert.equal(call({
    ...appendOk, session_found: false, space_mismatch: null,
    already_complete: null, offset_mismatch: null,
    offset_text: null, total_text: null, chunk_length_text: null,
    exceeds_total: null,
  }).action, "refuse_not_found");
  assert.equal(call({
    ...appendOk, space_mismatch: true,
    already_complete: null, offset_mismatch: null,
    offset_text: null, total_text: null, chunk_length_text: null,
    exceeds_total: null,
  }).action, "refuse_not_found");
  assert.equal(call({
    ...appendOk, already_complete: true,
    offset_mismatch: null, offset_text: null,
    total_text: null, chunk_length_text: null,
  }).action, "refuse_complete");
  assert.equal(call({
    ...appendOk, offset_mismatch: true, offset_text: null,
    total_text: null, chunk_length_text: null,
  }).action, "refuse_offset");
  assert.equal(call({
    ...appendOk, chunk_length_text: "4",
    exceeds_total: true,
  }).action, "refuse_exceeds");
  assert.equal(call(appendOk).action, "append_ok");
  const commit = call({
    phase: "append_commit", offset_text: "2",
    chunk_length_text: "3",
  });
  assert.equal(commit.action, "append_commit");
  assert.equal(commit.new_offset_text, "5");
});

test("complete gate", () => {
  assert.equal(call({
    phase: "complete", session_found: true,
    space_mismatch: false, offset_mismatch_total: true,
  }).action, "refuse_incomplete");
  assert.equal(call({
    phase: "complete", session_found: true,
    space_mismatch: false, offset_mismatch_total: false,
  }).action, "complete_ok");
});

test("bad facts and space guard fail closed", () => {
  assert.throws(() => call({ phase: "create" }));
  assert.throws(() => call({ phase: "nope" }));
  assert.throws(() => call({
    ...createOk, space_id: "other",
  }));
  assert.throws(() => dispatchResumableUpload({
    space_id: " ", method: "resumable_upload",
    params: createOk,
  }));
});
