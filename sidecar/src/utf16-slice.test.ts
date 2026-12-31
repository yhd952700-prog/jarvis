import assert from "node:assert/strict";
import test from "node:test";
import { dispatchUtf16Slice } from "./utf16-slice.ts";

// unit_classes: 0 other, 1 high surrogate, 2 low surrogate.
// "a🤖b" units: a, high, low, b ; codepoints 1,2,1 units.
function judge(params: Record<string, unknown>) {
  return dispatchUtf16Slice({
    space_id: "global_legacy",
    method: "judge",
    params,
  }) as Record<string, unknown>;
}
const robot = {
  unit_classes: [0, 1, 2, 0],
  cp_units: [1, 2, 1],
  cp_space: [0, 0, 0],
  text_ok: true,
  text_type: "str",
};
const num = (text: string, kind = "int") => ({ kind, text, type: kind });

test("avoid trailing high surrogate break", () => {
  assert.equal(judge({ ...robot, mode: "avoid", start: num("0"), end: num("2") }).action, "end_minus_1");
  assert.equal(judge({ ...robot, mode: "avoid", start: num("0"), end: num("3") }).action, "return_end");
  // "🤖b": end 1, adjusted 0 not > start 0 -> end+1
  const r = judge({ unit_classes: [1, 2, 0], cp_units: [2, 1], cp_space: [0, 0], text_ok: true, text_type: "str", mode: "avoid", start: num("0"), end: num("1") });
  assert.equal(r.action, "end_plus_1");
});

test("slice negative indices and surrogate pair boundaries", () => {
  const hello = { unit_classes: [0,0,0,0,0,0,0,0,0,0,0], cp_units: Array(11).fill(1), cp_space: [0,0,0,0,0,1,0,0,0,0,0], text_ok: true, text_type: "str" };
  assert.deepEqual(judge({ ...hello, mode: "slice", start: num("-5"), end: null }), { action: "range", from: 6, to: 11 });
  // "👨👩" slice 1..3 -> empty after pair adjustments
  const pair = { unit_classes: [1,2,1,2], cp_units: [2,2], cp_space: [0,0], text_ok: true, text_type: "str" };
  assert.deepEqual(judge({ ...pair, mode: "slice", start: num("1"), end: num("3") }), { action: "range", from: 2, to: 2 });
});

test("truncate floor limit and marker reserve/trim", () => {
  const hello = { unit_classes: Array(11).fill(0), cp_units: Array(11).fill(1), cp_space: [0,0,0,0,0,1,0,0,0,0,0], text_ok: true, text_type: "str" };
  assert.deepEqual(judge({ ...hello, mode: "clip", max_len: num("5.7", "float") }), { action: "range", from: 0, to: 5 });
  assert.deepEqual(judge({ ...hello, mode: "clip", max_len: num("20") }), { action: "whole" });
  const spaced = { unit_classes: Array(13).fill(0), cp_units: Array(13).fill(1), cp_space: [0,0,0,0,0,1,1,1,0,0,0,0,0], text_ok: true, text_type: "str" };
  assert.deepEqual(
    judge({ ...spaced, mode: "marker", max_len: num("9"), reserve: num("3"), trim_end: true }),
    { action: "marker", from: 0, to: 5, whole_prefix: false, cp_to: 5 },
  );
});

test("error codes and space guard", () => {
  assert.equal(judge({ ...robot, mode: "clip", max_len: num("inf", "float") }).error, "floor_overflow");
  assert.equal(judge({ ...robot, mode: "clip", max_len: num("nan", "float") }).error, "floor_nan");
  assert.equal(judge({ ...robot, mode: "slice", start: num("x", "other"), end: null }).error, "start_compare");
  assert.throws(
    () => dispatchUtf16Slice({ space_id: "global_legacy", method: "judge", params: { utf16_slice_space_id: "other" } }),
    /space/,
  );
});
