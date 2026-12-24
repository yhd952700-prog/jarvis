import assert from "node:assert/strict";
import test from "node:test";
import {
  dispatchVoiceTurns,
} from "./voice-turns-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchVoiceTurns({
    space_id: "global_legacy", method: "voice_turns", params,
  });
}

test("start rotation drops only the overflow past 200", () => {
  assert.equal(call({ phase: "start", count_before: 0 }).drop, 0);
  assert.equal(call({ phase: "start", count_before: 199 }).drop, 0);
  assert.equal(call({ phase: "start", count_before: 200 }).drop, 1);
  assert.equal(call({ phase: "start", count_before: 204 }).drop, 5);
});

test("note selects the first match only", () => {
  assert.equal(
    call({ phase: "note", matches: [false, true, true] }).index, 1);
  assert.equal(
    call({ phase: "note", matches: [false, false] }).index, -1);
  assert.equal(call({ phase: "note", matches: [] }).index, -1);
});

test("finish transcript gate needs a match and truthiness", () => {
  assert.deepEqual(
    call({
      phase: "finish", matches: [true], transcript_truthy: true,
    }),
    { action: "ok", index: 0, set_transcript: true });
  assert.deepEqual(
    call({
      phase: "finish", matches: [true], transcript_truthy: false,
    }),
    { action: "ok", index: 0, set_transcript: false });
  assert.deepEqual(
    call({
      phase: "finish", matches: [false], transcript_truthy: null,
    }),
    { action: "ok", index: -1, set_transcript: false });
});

test("list filters and clamps max(1, min(100, limit))", () => {
  assert.deepEqual(
    call({
      phase: "list", matches: [true, false, true],
      limit_lt_100: false, limit_gt_1: null,
    }),
    { action: "ok", indices: [0, 2], clamp: "hundred" });
  assert.equal(call({
    phase: "list", matches: [], limit_lt_100: true, limit_gt_1: false,
  }).clamp, "one");
  assert.equal(call({
    phase: "list", matches: [], limit_lt_100: true, limit_gt_1: true,
  }).clamp, "limit");
});

test("space guard and unknown phase refuse", () => {
  assert.throws(
    () => dispatchVoiceTurns({
      space_id: "global_legacy", method: "voice_turns",
      params: { phase: "start", count_before: 0, space_id: "other" },
    }),
    /space does not match/);
  assert.throws(
    () => call({ phase: "nope" }), /unknown voice turns phase/);
});
