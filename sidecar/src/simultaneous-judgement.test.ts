import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchSimultaneous,
  SimultaneousCoreError,
} from "./simultaneous-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchSimultaneous({
    space_id: "global_legacy",
    method: "simultaneous",
    params,
  });
}

test("init gates in old order", () => {
  assert.deepEqual(call({
    phase: "init", translate_present: false, target_len: 0,
  }), { action: "raise_no_translate" });
  assert.deepEqual(call({
    phase: "init", translate_present: true, target_len: 0,
  }), { action: "raise_target" });
  assert.deepEqual(call({
    phase: "init", translate_present: true, target_len: 2,
  }), { action: "ok" });
});

test("partial never commits; commit gates in old order", () => {
  assert.deepEqual(call({ phase: "partial" }),
    { action: "display", committed: false });
  assert.deepEqual(call({
    phase: "commit_gate", src_len: 0, bound_state: 1,
  }), { action: "raise_empty_sentence" });
  assert.deepEqual(call({
    phase: "commit_gate", src_len: 3, bound_state: 1,
  }), { action: "raise_bounds" });
  assert.deepEqual(call({
    phase: "commit_gate", src_len: 3, bound_state: 2,
  }), { action: "raise_bound_type" });
  assert.deepEqual(call({
    phase: "commit_gate", src_len: 3, bound_state: 0,
  }), { action: "translate" });
});

test("translated gate, spoken verdict, subtitles, stats", () => {
  assert.deepEqual(call({
    phase: "translated", translated_len: 0, speak_present: true,
  }), { action: "raise_empty_translation" });
  assert.deepEqual(call({
    phase: "translated", translated_len: 4, speak_present: false,
  }), { action: "commit", spoken: false });
  assert.deepEqual(call({
    phase: "translated", translated_len: 4, speak_present: true,
  }), { action: "commit", spoken: true });
  assert.deepEqual(call({ phase: "subtitles", committed_count: 3 }),
    { action: "ok", indices: [0, 1, 2] });
  assert.deepEqual(call({
    phase: "stats", committed_count: 3, spoken_count: 2,
  }), {
    action: "ok", sentences: 3, spoken: 2, mode: "sentence-level",
  });
});

test("space mismatch refused", () => {
  assert.throws(
    () => call({
      phase: "partial", simultaneous_space_id: "other",
    }),
    SimultaneousCoreError);
});
