// Music audio-metadata judgement core tests
// (dual285 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  AudioMetadataCoreError,
  dispatchAudioMetadata,
} from "./audio-metadata-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchAudioMetadata({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

function reason(method: string, params: Record<string, unknown>) {
  try {
    judge(method, params);
  } catch (error) {
    assert.ok(error instanceof AudioMetadataCoreError);
    return (error as AudioMetadataCoreError).reason;
  }
  throw new Error("expected refusal");
}

function frame(
  id: string, payload: number[], major = 3,
): number[] {
  const size = major === 4
    ? [
      (payload.length >> 21) & 0x7f,
      (payload.length >> 14) & 0x7f,
      (payload.length >> 7) & 0x7f,
      payload.length & 0x7f,
    ]
    : [
      (payload.length >> 24) & 0xff,
      (payload.length >> 16) & 0xff,
      (payload.length >> 8) & 0xff,
      payload.length & 0xff,
    ];
  return [
    ...[...id].map((c) => c.charCodeAt(0)),
    ...size, 0, 0, ...payload,
  ];
}

function mp3(frames: number[], major = 3): number[] {
  const size = frames.length;
  return [
    0x49, 0x44, 0x33, major, 0, 0,
    (size >> 21) & 0x7f, (size >> 14) & 0x7f,
    (size >> 7) & 0x7f, size & 0x7f,
    ...frames,
  ];
}

const utf8 = (text: string) => [
  3, ...new TextEncoder().encode(text),
];

test("dispatch verdicts", () => {
  assert.deepEqual(
    judge("dispatch", { is_file: false, suffix_lower: null }),
    { action: "not_found" });
  assert.deepEqual(
    judge("dispatch", { is_file: true, suffix_lower: ".wav" }),
    { action: "wav" });
  assert.deepEqual(
    judge("dispatch", { is_file: true, suffix_lower: ".mp3" }),
    { action: "mp3" });
  assert.deepEqual(
    judge("dispatch", { is_file: true, suffix_lower: ".flac" }),
    { action: "unsupported" });
  assert.equal(
    reason("dispatch", { is_file: "yes" }), "bad_facts");
});

test("wav duration verdicts", () => {
  const intFact = (value: number) => ({
    kind: "int",
    text: `0x${value.toString(16)}`,
    type_name: "int",
  });
  assert.deepEqual(
    judge("wav_duration", {
      frames: intFact(22050),
      rate: intFact(44100),
      rate_truthy: true,
    }),
    { duration_text: "0.5" });
  assert.deepEqual(
    judge("wav_duration", {
      frames: intFact(10),
      rate: intFact(0),
      rate_truthy: false,
    }),
    { duration_text: null });
  assert.equal(
    reason("wav_duration", {
      frames: { kind: "str", type_name: "str" },
      rate: intFact(44100),
      rate_truthy: true,
    }),
    "type_error_div");
  assert.deepEqual(
    judge("wav_error", { error_kind: "eof_error" }),
    { action: "not_readable_wav" });
});

test("mp3 id3 verdicts", () => {
  const data = mp3([
    ...frame("TIT2", utf8("Blue Sky")),
    ...frame("TPE1", [0, ...new TextEncoder().encode("Band")]),
    ...frame("TALB", [1, 0xff, 0xfe, 0x47, 0, 0x72, 0]),
    ...frame("COMM", utf8("ignored")),
  ]);
  assert.deepEqual(judge("mp3", { data_bytes: data }), {
    format: "mp3",
    title: "Blue Sky",
    artist: "Band",
    album: "Gr",
  });
  assert.deepEqual(
    judge("mp3", { data_bytes: [0xff, 0xfb, 0, 0] }),
    { format: "mp3", title: "", artist: "", album: "" });
  assert.equal(
    reason("mp3", { data_bytes: mp3([], 2) }),
    "unsupported_major");
  // v2.4 syncsafe frame length with a long title.
  const long = mp3(
    frame("TIT2", utf8("x".repeat(200)), 4), 4);
  assert.equal(
    (judge("mp3", { data_bytes: long }).title as string).length,
    200);
});

test("space guard and unknown method", () => {
  assert.throws(
    () => dispatchAudioMetadata({
      space_id: "global_legacy",
      method: "mp3",
      params: { data_bytes: [], space_id: "space-a" },
    }),
    (error: unknown) => error instanceof AudioMetadataCoreError
      && error.reason === "space_mismatch");
  assert.equal(reason("nope", {}), "unknown_method");
});
