import assert from "node:assert/strict";
import test from "node:test";
import { dispatchBriefingSpeech } from "./briefing-speech.ts";

// cls: 0 other, 1 space, 2 newline, 3 [, 4 ], 5 (, 6 ), 7 #, 8 >,
// 9 *, 10 `, 11 _, 12 ~, 13 -, 14 bullet, 15 middot, 16 digit,
// 17 ., 18 、, 19 h, 20 t, 21 p, 22 s, 23 :, 24 /, 25 sentence punct.
// -1 unit = inserted space.
function clean(classes: number[]) {
  return dispatchBriefingSpeech({
    space_id: "global_legacy",
    method: "clean",
    params: { classes },
  }) as { units: number[] };
}

function split(classes: number[], max: string, kind = "int") {
  return dispatchBriefingSpeech({
    space_id: "global_legacy",
    method: "split",
    params: { classes, max_kind: kind, max_text: max, max_type: "str" },
  }) as { chunks: number[][]; error?: string };
}

test("markdown link keeps label, url and marks drop, ws collapses", () => {
  // "# [ab](https://x)  c" -> "ab c"
  const classes = [
    7, 1, 3, 0, 0, 4, 5, 19, 20, 20, 21, 22, 23, 24, 24, 0, 6, 1, 1, 0,
  ];
  assert.deepEqual(clean(classes).units, [3, 4, -1, 19]);
});

test("list markers drop at line starts only", () => {
  // "- ab\n2. cd - ef" -> "ab cd - ef"
  const classes = [13, 1, 0, 0, 2, 16, 17, 1, 0, 0, 1, 13, 1, 0, 0];
  assert.deepEqual(clean(classes).units, [
    2, 3, -1, 8, 9, -1, 11, -1, 13, 14,
  ]);
});

test("split packs sentences and hard-cuts long ones", () => {
  // "ab。cd。ef" max 4 -> ["ab。", "cd。", "ef"] by unit indices
  const classes = [0, 0, 25, 0, 0, 25, 0, 0];
  assert.deepEqual(split(classes, "4").chunks, [[0, 1, 2], [3, 4, 5], [6, 7]]);
  // "abcdef" max 2 -> hard cuts
  assert.deepEqual(split([0, 0, 0, 0, 0, 0], "2").chunks, [
    [0, 1],
    [2, 3],
    [4, 5],
  ]);
  assert.deepEqual(split([1, 1], "2").chunks, []);
});

test("float and other max error codes, nonpositive guard", () => {
  assert.equal(split([0, 0], "4.5", "float").error, undefined);
  assert.equal(split([0, 0, 0, 0, 0, 0], "4.5", "float").error, "slice_type");
  assert.equal(split([0], "x", "other").error, "max_compare");
  assert.equal(split([0], "0").error, "max_nonpositive");
  assert.deepEqual(split([1], "0").chunks, []);
});

test("space guard refuses cross-space claim", () => {
  assert.throws(
    () =>
      dispatchBriefingSpeech({
        space_id: "global_legacy",
        method: "clean",
        params: { classes: [], briefing_speech_space_id: "other" },
      }),
    /space/,
  );
});
