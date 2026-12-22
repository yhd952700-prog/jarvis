import assert from "node:assert/strict";
import test from "node:test";
import { dispatchPerception } from "./perception-judgement.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchPerception({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

test("text: first hit keyword wins, empty is EMPTY", () => {
  assert.deepEqual(
    call("text", { word_count: 5, keyword_hits: [0, 2, 1] }),
    { entity_index: 1, state: "UNDERSTOOD", confidence: 1 },
  );
  assert.deepEqual(
    call("text", { word_count: 0, keyword_hits: [0, 0] }),
    { entity_index: -1, state: "EMPTY", confidence: 0 },
  );
  assert.deepEqual(call("text", { word_count: 3, keyword_hits: [] }), {
    entity_index: -1,
    state: "UNDERSTOOD",
    confidence: 1,
  });
});

test("ocr: entity/state from text presence, confidence is line mean", () => {
  const out = call("ocr", {
    has_text: true,
    confidences: [
      { kind: "finite", value: 0.8 },
      { kind: "finite", value: 0.6 },
    ],
  });
  assert.equal(out.entity_kind, "text");
  assert.equal(out.state, "UNDERSTOOD");
  assert.deepEqual(out.confidence, { kind: "finite", value: 0.7 });
  assert.deepEqual(call("ocr", { has_text: false, confidences: [] }), {
    entity_kind: null,
    state: "EMPTY",
    confidence: { kind: "finite", value: 0 },
  });
});

test("audio: speech entity only with text", () => {
  assert.deepEqual(call("audio", { has_text: true }), {
    entity_kind: "speech",
    state: "UNDERSTOOD",
    confidence: 1,
  });
  assert.deepEqual(call("audio", { has_text: false }), {
    entity_kind: null,
    state: "EMPTY",
    confidence: 0,
  });
});

test("video: dedupe first occurrence, timeline sorted by first seen", () => {
  const out = call("video", {
    frames: [
      { at: { kind: "finite", value: 2 }, groups: [0, 1] },
      { at: { kind: "finite", value: 0.5 }, groups: [1, 2] },
      { at: { kind: "finite", value: 3 }, groups: [0] },
    ],
  });
  assert.deepEqual(out.timeline, [
    { group: 0, first_seen: { kind: "finite", value: 2 } },
    { group: 1, first_seen: { kind: "finite", value: 2 } },
    { group: 2, first_seen: { kind: "finite", value: 0.5 } },
  ].sort((a, b) => a.first_seen.value - b.first_seen.value));
  assert.equal(out.entity_kind, "video-text");
  assert.equal(out.state, "UNDERSTOOD");
  assert.equal(out.confidence, 1);
  assert.equal(out.frame_count, 3);
  const empty = call("video", { frames: [] });
  assert.equal(empty.entity_kind, null);
  assert.equal(empty.state, "EMPTY");
  assert.equal(empty.confidence, 0);
});

test("combine: part kinds, counts and overall state", () => {
  const out = call("combine", {
    items: [
      { is_understood: true, is_engine_unavailable: false, has_text: true },
      { is_understood: false, is_engine_unavailable: true, has_text: false },
      { is_understood: true, is_engine_unavailable: false, has_text: false },
      { is_understood: false, is_engine_unavailable: false, has_text: true },
    ],
  });
  assert.deepEqual(out.parts, ["text", "unavailable", "skip", "skip"]);
  assert.equal(out.understood_count, 2);
  assert.equal(out.total_count, 4);
  assert.equal(out.state, "PARTIAL");
  assert.equal(call("combine", { items: [] }).state, "EMPTY");
  assert.equal(
    call("combine", {
      items: [
        { is_understood: true, is_engine_unavailable: false, has_text: true },
      ],
    }).state,
    "UNDERSTOOD",
  );
});

test("status: modality availability derives from engine facts", () => {
  const out = call("status", {
    ocr_available: true,
    stt_available: false,
    stt_model_ready: true,
    video_decoder_available: true,
  }) as Record<string, Record<string, unknown>>;
  assert.equal(out.image.available, true);
  assert.equal(out.screen.available, true);
  assert.equal(out.audio.available, false);
  assert.equal(out.audio.model_ready, true);
  assert.equal(out.video.available, true);
  assert.equal(out.video.engine_kind, "pyav+rapidocr");
  assert.equal(out.text.available, true);
  assert.equal(out.ready_count, 4);
  assert.equal(out.total_count, 5);
  const down = call("status", {
    ocr_available: false,
    stt_available: false,
    stt_model_ready: false,
    video_decoder_available: true,
  }) as Record<string, Record<string, unknown>>;
  assert.equal(down.video.available, false);
  assert.equal(down.video.engine_kind, "pyav+rapidocr");
  assert.equal(down.ready_count, 1);
});

test("perceiver kind, stub and video clamp", () => {
  assert.deepEqual(
    call("perceiver", {
      is_text: false, is_image: false, is_screen: false,
      is_audio: true, is_video: false, has_filename: true,
    }),
    { kind: "audio", audio_filename_override: true },
  );
  assert.deepEqual(
    call("perceiver", {
      is_text: false, is_image: false, is_screen: false,
      is_audio: false, is_video: false, has_filename: false,
    }),
    { kind: "stub", audio_filename_override: false },
  );
  assert.deepEqual(call("stub", {}), {
    entity_kind: null, state: "NOT_IMPLEMENTED", confidence: 0,
  });
  assert.deepEqual(call("video_clamp", { error: false, value: 0 }), {
    source: "judged", max_frames: 1,
  });
  assert.deepEqual(call("video_clamp", { error: false, value: 999 }), {
    source: "judged", max_frames: 60,
  });
  assert.deepEqual(call("video_clamp", { error: true, value: 0 }), {
    source: "error",
  });
});

test("space guard refuses cross-space claim", () => {
  assert.throws(
    () => call("audio", { has_text: true, space_id: "other" }),
    /space/,
  );
  assert.throws(
    () => call("audio", { has_text: true, perception_space_id: "other" }),
    /space/,
  );
});
