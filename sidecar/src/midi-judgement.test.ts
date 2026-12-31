// Music MIDI judgement core tests (dual284 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  MidiCoreError,
  dispatchMidi,
} from "./midi-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchMidi({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

function reason(method: string, params: Record<string, unknown>) {
  try {
    judge(method, params);
  } catch (error) {
    assert.ok(error instanceof MidiCoreError);
    return (error as MidiCoreError).reason;
  }
  throw new Error("expected refusal");
}

const HEADER = [
  0x4d, 0x54, 0x68, 0x64, 0, 0, 0, 6, 0, 0, 0, 1, 0x01, 0xe0,
];
function track(events: number[]): number[] {
  return [
    ...HEADER, 0x4d, 0x54, 0x72, 0x6b,
    0, 0, 0, events.length, ...events,
  ];
}
const SONG = track([
  0, 0x90, 60, 64, 0x83, 0x60, 0x80, 60, 64, 0, 0xff, 0x2f, 0,
]);

test("parse verdicts", () => {
  assert.deepEqual(
    judge("parse", { data_kind: "bytes", data_bytes: SONG }),
    {
      format: 0,
      track_count: 1,
      ticks_per_quarter: 480,
      notes: [[60, 64, 0, 0, 480]],
      duration_seconds: 0.5,
    });
  // Running status + velocity-zero off + unclosed note.
  const running = track([
    0, 0x91, 62, 70, 10, 64, 71, 10, 62, 0,
  ]);
  const verdict = judge(
    "parse", { data_kind: "bytes", data_bytes: running });
  assert.deepEqual(verdict.notes, [
    [62, 70, 1, 0, 20],
    [64, 71, 1, 10, 10],
  ]);
  assert.equal(
    reason("parse", { data_kind: "bytes", data_bytes: [] }),
    "empty_data");
  assert.equal(
    reason("parse", { data_kind: "other", data_nonempty: true }),
    "missing_mthd");
  assert.equal(
    reason("parse", {
      data_kind: "bytes",
      data_bytes: track([0, 62, 64]),
    }),
    "running_status_without_prior");
});

test("transpose verdicts", () => {
  const verdict = judge("transpose", {
    data_kind: "bytes",
    data_bytes: SONG,
    semi_is_zero: false,
    semi_kind: "int",
    semi_value_text: "2",
  });
  assert.equal(verdict.unchanged, false);
  assert.deepEqual(verdict.patches, [[24, 62], [29, 62]]);
  assert.deepEqual(
    judge("transpose", {
      data_kind: "bytes",
      data_bytes: SONG,
      semi_is_zero: true,
      semi_kind: "int",
      semi_value_text: "0",
    }),
    { unchanged: true, patches: [] });
  assert.equal(
    reason("transpose", {
      data_kind: "bytes",
      data_bytes: SONG,
      semi_is_zero: false,
      semi_kind: "int",
      semi_value_text: "100",
    }),
    "transpose_out_of_range");
  // Drum channel exempt even out of range.
  const drum = track([0, 0x99, 127, 64, 0, 0x89, 127, 64]);
  assert.deepEqual(
    judge("transpose", {
      data_kind: "bytes",
      data_bytes: drum,
      semi_is_zero: false,
      semi_kind: "int",
      semi_value_text: "12",
    }).patches,
    []);
});

test("stats verdicts", () => {
  assert.deepEqual(
    judge("stats", { pitch_texts: ["60", "64", "60"] }),
    {
      note_count: 3,
      pitch_min_text: "60",
      pitch_max_text: "64",
      histogram: [["60", 2], ["64", 1]],
    });
  assert.deepEqual(
    judge("stats", { pitch_texts: [] }),
    {
      note_count: 0,
      pitch_min_text: null,
      pitch_max_text: null,
      histogram: [],
    });
});

test("refusals", () => {
  assert.equal(reason("nope", {}), "unknown_method");
  assert.equal(
    reason("parse", { data_kind: "bytes", data_bytes: [0, 300] }),
    "bad_facts");
  assert.equal(
    reason("stats", { pitch_texts: ["x"] }),
    "bad_facts");
  assert.throws(
    () => dispatchMidi({
      space_id: "global_legacy",
      method: "stats",
      params: { pitch_texts: [], midi_space_id: "other" },
    }),
    (error: unknown) =>
      error instanceof MidiCoreError
      && error.reason === "space_mismatch");
  assert.throws(
    () => dispatchMidi({ method: "stats", params: {} }),
    (error: unknown) =>
      error instanceof MidiCoreError
      && error.reason === "space_missing");
});
