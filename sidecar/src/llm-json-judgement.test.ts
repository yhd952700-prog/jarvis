import assert from "node:assert/strict";
import test from "node:test";

import { dispatchLlmJson } from "./llm-json-judgement.ts";

function call(params: Record<string, unknown>, method: string) {
  return dispatchLlmJson({ space_id: "global_legacy", method, params });
}

test("input and length gates", () => {
  assert.deepEqual(
    call({ is_str: false }, "input_gate"),
    { action: "raise_no_content", message: "模型没有返回内容" });
  assert.deepEqual(
    call({ is_str: true, strip_empty: true }, "input_gate"),
    { action: "raise_no_content", message: "模型没有返回内容" });
  assert.deepEqual(
    call({ is_str: true, strip_empty: false }, "input_gate"),
    { action: "probe_length" });
  assert.deepEqual(
    call({ is_str: true, strip_error: true }, "input_gate"),
    { action: "raise", source: "input_strip" });
  assert.deepEqual(
    call({ length_str: "1000000" }, "length_gate"),
    { action: "probe_strip" });
  assert.deepEqual(
    call({ length_str: "1000001" }, "length_gate"),
    { action: "raise_too_long", message: "模型输出过长，拒绝修复解析" });
  assert.deepEqual(
    call({ length_error: true }, "length_gate"),
    { action: "raise", source: "length" });
});

test("fence gates", () => {
  assert.deepEqual(
    call({ starts_fence: false }, "fence_gate"),
    { action: "probe_import" });
  assert.deepEqual(
    call({ starts_fence: true, newline_is_minus_one: true }, "fence_gate"),
    { action: "probe_tail" });
  assert.deepEqual(
    call({ starts_fence: true, newline_is_minus_one: false }, "fence_gate"),
    { action: "slice_head" });
  assert.deepEqual(
    call({ ends_fence: true }, "tail_gate"), { action: "slice_tail" });
  assert.deepEqual(
    call({ ends_fence: false }, "tail_gate"), { action: "probe_import" });
  assert.deepEqual(
    call({ rstrip_error: true }, "tail_slice"),
    { action: "raise", source: "tail_rstrip" });
});

test("opener order and repair outcome", () => {
  assert.deepEqual(
    call({}, "import_gate"),
    { action: "opener", opener: "[", opener_index: 0 });
  assert.deepEqual(
    call({ import_error: true }, "import_gate"),
    { action: "raise", source: "import" });
  assert.deepEqual(
    call({ opener_index: 0, index_is_minus_one: true }, "opener_find"),
    { action: "opener", opener: "{", opener_index: 1 });
  assert.deepEqual(
    call({ opener_index: 1, index_is_minus_one: true }, "opener_find"),
    { action: "raise_not_json", message: "模型输出不是合法 JSON" });
  assert.deepEqual(
    call({ opener_index: 0, result_accepted: true }, "repair_outcome"),
    { action: "accept" });
  assert.deepEqual(
    call({ opener_index: 0, result_accepted: false }, "repair_outcome"),
    { action: "opener", opener: "{", opener_index: 1 });
  assert.deepEqual(
    call({ opener_index: 1, loads_error: true }, "repair_outcome"),
    { action: "raise", source: "repair_loads" });
});

test("space guard and unknown method", () => {
  assert.throws(
    () => dispatchLlmJson({
      space_id: "global_legacy", method: "input_gate",
      params: { space_id: "other" },
    }),
    /space does not match/);
  assert.throws(
    () => call({}, "nope"), /unknown llm-json method/);
});
