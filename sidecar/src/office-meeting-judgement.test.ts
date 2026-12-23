import assert from "node:assert/strict";
import test from "node:test";

import {
  OfficeMeetingCoreError,
  dispatchOfficeMeeting,
} from "./office-meeting-judgement.ts";

// Facts mirror the Python adapter: probe outcomes
// and exact float facts. Transcript text, speaker
// names and titles never cross.
function fin(repr: string) {
  return { kind: "finite", repr };
}

function align(params: Record<string, unknown>) {
  return dispatchOfficeMeeting({
    space_id: "sp1",
    method: "align_transcript",
    params,
  });
}

test("space gate refuses invalid claims", () => {
  assert.deepEqual(
    align({ phase: "space", space_kind: "blank", error_source: null }),
    { action: "refuse_space" },
  );
  assert.deepEqual(
    align({ phase: "space", space_kind: "ok", error_source: "space_probe" }),
    { action: "raise", source: "space_probe" },
  );
});

test("span gates keep legacy refusals", () => {
  assert.deepEqual(
    align({
      phase: "turn_span", pull: "item", error_source: "span_probe",
      error_kind: "converted", start: null, end: null,
    }),
    { action: "refuse_span_seconds" },
  );
  assert.deepEqual(
    align({
      phase: "segment_span", pull: "item", error_source: null,
      error_kind: null, start: fin("2"), end: fin("1"),
    }),
    { action: "refuse_span_invalid" },
  );
  assert.deepEqual(
    align({
      phase: "segment_span", pull: "item", error_source: null,
      error_kind: null, start: { kind: "nan" }, end: fin("1"),
    }),
    { action: "refuse_span_invalid" },
  );
  assert.deepEqual(
    align({
      phase: "turn_span", pull: "end", error_source: null,
      error_kind: null, start: null, end: null,
    }),
    { action: "done" },
  );
});

test("turn speaker and segment text gates", () => {
  assert.deepEqual(
    align({ phase: "turn_speaker", error_source: null, speaker_none: true }),
    { action: "refuse_speaker_missing" },
  );
  assert.deepEqual(
    align({
      phase: "segment_text", error_source: null,
      text_nonempty: false, speaker_none: null,
    }),
    { action: "skip" },
  );
  assert.deepEqual(
    align({
      phase: "segment_text", error_source: null,
      text_nonempty: true, speaker_none: true,
    }),
    { action: "include" },
  );
});

test("align sorts and picks max overlap first-wins", () => {
  const row = (
    start: string, end: string, speakerNone: boolean,
    lt: boolean[], eq: boolean[],
  ) => ({
    start: fin(start), end: fin(end), speaker_none: speakerNone,
    text_lt: lt, text_eq: eq, speaker_cmp: {},
  });
  const verdict = align({
    phase: "align",
    error_source: null,
    turns: [
      { start: fin("0"), end: fin("2") },
      { start: fin("1"), end: fin("3") },
    ],
    rows: [
      row("1", "2", true, [false, false], [true, false]),
      row("0", "1", false, [true, false], [false, true]),
    ],
  });
  // Row 1 first (earlier start, own speaker); row 0
  // overlaps both turns by 1s, first turn wins ties.
  assert.deepEqual(verdict, {
    action: "aligned",
    order: [
      { row: 1, source: "segment", turn: null },
      { row: 0, source: "turn", turn: 0 },
    ],
  });
});

test("align no positive overlap stays unknown", () => {
  const verdict = align({
    phase: "align",
    error_source: null,
    turns: [{ start: fin("5"), end: fin("6") }],
    rows: [{
      start: fin("0"), end: fin("5"), speaker_none: true,
      text_lt: [false], text_eq: [true], speaker_cmp: {},
    }],
  });
  assert.deepEqual(verdict, {
    action: "aligned",
    order: [{ row: 0, source: "none", turn: null }],
  });
});

test("label verdicts dedupe attendees and count unknown", () => {
  assert.deepEqual(
    align({
      phase: "label", unknown: true, error_source: null,
      label_eq_attendee: null,
    }),
    { action: "unknown" },
  );
  assert.deepEqual(
    align({
      phase: "label", unknown: false, error_source: null,
      label_eq_attendee: false,
    }),
    { action: "append" },
  );
  assert.deepEqual(
    align({
      phase: "label", unknown: false, error_source: null,
      label_eq_attendee: true,
    }),
    { action: "duplicate" },
  );
});

test("probe and minutes phases raise captured errors", () => {
  assert.deepEqual(
    align({ phase: "probe", error_source: "names_probe" }),
    { action: "raise", source: "names_probe" },
  );
  assert.deepEqual(
    dispatchOfficeMeeting({
      space_id: "sp1",
      method: "minutes_input",
      params: { phase: "minutes", error_source: null },
    }),
    { action: "project" },
  );
});

test("cross-space claim and unknown method refused", () => {
  assert.throws(
    () => dispatchOfficeMeeting({
      space_id: "sp1",
      method: "align_transcript",
      params: {
        phase: "probe", error_source: null,
        office_meeting_space_id: "sp2",
      },
    }),
    OfficeMeetingCoreError,
  );
  assert.throws(
    () => dispatchOfficeMeeting({
      space_id: "sp1", method: "nope", params: {},
    }),
    OfficeMeetingCoreError,
  );
});

test("align exact tie uses later-vs-earlier speaker lt", () => {
  const verdict = align({
    phase: "align",
    error_source: null,
    turns: [],
    rows: [
      {
        start: fin("0"), end: fin("1"), speaker_none: false,
        text_lt: [false, false], text_eq: [true, true],
        speaker_cmp: { "1": { eq: false, lt: true } },
      },
      {
        start: fin("0"), end: fin("1"), speaker_none: false,
        text_lt: [false, false], text_eq: [true, true],
        speaker_cmp: {},
      },
    ],
  });
  // lt means row 1 speaker < row 0 speaker.
  assert.deepEqual(verdict, {
    action: "aligned",
    order: [
      { row: 1, source: "segment", turn: null },
      { row: 0, source: "segment", turn: null },
    ],
  });
});
