import assert from "node:assert/strict";
import test from "node:test";
import { dispatchSubtitleSegments } from "./subtitle-segments.ts";

function clean(segments: unknown[]) {
  return dispatchSubtitleSegments({
    space_id: "global_legacy",
    method: "clean",
    params: { segments },
  }) as { rows?: unknown[]; code?: string; index?: number };
}

test("empty-text segments skip before time validation, sort stable", () => {
  const out = clean([
    { index: 0, text_present: true, start_kind: "finite", start: 2, end_kind: "finite", end: 3, speaker_present: true, speaker: 1 },
    { index: 1, text_present: false, start_kind: "finite", start: 9, end_kind: "finite", end: 1, speaker_present: false },
    { index: 2, text_present: true, start_kind: "finite", start: 0.0005, end_kind: "finite", end: 0.0015, speaker_present: false },
  ]);
  assert.deepEqual(out.rows, [
    { index: 2, start_ms: 0, end_ms: 2, speaker_label: null },
    { index: 0, start_ms: 2000, end_ms: 3000, speaker_label: 2 },
  ]);
});

test("invalid time and field errors keep old order", () => {
  assert.equal(clean([
    { index: 0, text_present: true, start_kind: "finite", start: 2, end_kind: "finite", end: 1, speaker_error: true },
  ]).code, "invalid_time");
  const err = clean([
    { index: 0, text_present: true, start_error: true, end_kind: "finite", end: 1 },
  ]);
  assert.equal(err.code, "field_error");
  assert.equal(err.index, 0);
});

test("nan passes validation, inf ms overflows as code", () => {
  const nan = clean([
    { index: 0, text_present: true, start_kind: "nan", end_kind: "finite", end: 1, speaker_present: false },
  ]);
  assert.equal(nan.code, "ms_nan");
  const inf = clean([
    { index: 0, text_present: true, start_kind: "finite", start: 0, end_kind: "pos_inf", speaker_present: false },
  ]);
  assert.equal(inf.code, "ms_overflow");
});

test("space guard refuses cross-space claim", () => {
  assert.throws(() => dispatchSubtitleSegments({
    space_id: "global_legacy", method: "clean",
    params: { segments: [], subtitle_segments_space_id: "other" },
  }), /space/);
});
