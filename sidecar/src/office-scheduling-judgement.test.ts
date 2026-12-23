import assert from "node:assert/strict";
import test from "node:test";

import {
  OfficeSchedulingCoreError,
  dispatchOfficeScheduling,
} from "./office-scheduling-judgement.ts";

// Facts mirror the Python adapter: probe outcomes
// and exact instant microseconds. Event ids/titles
// and owner strings never cross.
function aware(us: number) {
  return { aware: true, us: String(us) };
}
function naive(us: number) {
  return { aware: false, us: String(us) };
}

function conflicts(params: Record<string, unknown>) {
  return dispatchOfficeScheduling({
    space_id: "sp1",
    method: "find_conflicts",
    params,
  });
}

function slots(params: Record<string, unknown>) {
  return dispatchOfficeScheduling({
    space_id: "sp1",
    method: "find_free_slots",
    params,
  });
}

test("space gate refuses invalid claims", () => {
  assert.deepEqual(
    conflicts({
      phase: "space",
      space_kind: "blank",
      error_source: null,
    }),
    { action: "refuse_space" },
  );
  assert.deepEqual(
    conflicts({
      phase: "space",
      space_kind: "ok",
      error_source: "space_probe",
    }),
    { action: "raise", source: "space_probe" },
  );
});

test("aware and window gates keep legacy order", () => {
  assert.deepEqual(
    conflicts({
      phase: "aware",
      field: "event.start",
      kind: "tz_none",
      error_source: null,
    }),
    { action: "refuse_aware", field: "event.start" },
  );
  assert.deepEqual(
    conflicts({
      phase: "window_compare",
      start: aware(10),
      end: aware(10),
      error_source: null,
    }),
    { action: "refuse_window" },
  );
  assert.deepEqual(
    conflicts({
      phase: "window_compare",
      start: aware(10),
      end: naive(20),
      error_source: null,
    }),
    { action: "type_error" },
  );
});

test("buffer and owner gates", () => {
  assert.deepEqual(
    conflicts({
      phase: "buffer_gate",
      neg: true,
      error_source: null,
    }),
    { action: "refuse_buffer" },
  );
  assert.deepEqual(
    conflicts({
      phase: "owner_gate",
      matches: false,
      error_source: null,
    }),
    { action: "skip_event" },
  );
});

test("event order allows zero-length, refuses reversed", () => {
  assert.deepEqual(
    conflicts({
      phase: "event_order",
      end: aware(5),
      start: aware(5),
      error_source: null,
    }),
    { action: "proceed" },
  );
  assert.deepEqual(
    conflicts({
      phase: "event_order",
      end: aware(4),
      start: aware(5),
      error_source: null,
    }),
    { action: "refuse_event_order" },
  );
});

test("overlap is strict on both buffered edges", () => {
  assert.deepEqual(
    conflicts({
      phase: "overlap_first",
      ev_start: aware(100),
      end_plus_buf: aware(100),
      error_source: null,
    }),
    { action: "no_conflict" },
  );
  assert.deepEqual(
    conflicts({
      phase: "overlap_first",
      ev_start: aware(99),
      end_plus_buf: aware(100),
      error_source: null,
    }),
    { action: "overlap_first_true" },
  );
  assert.deepEqual(
    conflicts({
      phase: "overlap_second",
      start_minus_buf: aware(50),
      ev_end: aware(50),
      error_source: null,
    }),
    { action: "no_conflict" },
  );
  assert.deepEqual(
    conflicts({
      phase: "overlap_second",
      start_minus_buf: aware(49),
      ev_end: aware(50),
      error_source: null,
    }),
    { action: "conflict" },
  );
});

test("conflict sort is stable by event start", () => {
  assert.deepEqual(
    conflicts({
      phase: "sort_conflicts",
      starts: [aware(30), aware(10), aware(10), aware(20)],
      error_source: null,
    }),
    { action: "sorted", order: [1, 2, 3, 0] },
  );
});

test("free-slot positivity and slot gates", () => {
  assert.deepEqual(
    slots({
      phase: "positivity",
      duration_nonpos: false,
      step_nonpos: true,
      limit_nonpos: null,
      error_source: null,
    }),
    { action: "refuse_positive" },
  );
  assert.deepEqual(
    slots({
      phase: "slot_gate_first",
      cursor_end: aware(60),
      window_end: aware(60),
      error_source: null,
    }),
    { action: "check_limit" },
  );
  assert.deepEqual(
    slots({
      phase: "slot_gate_first",
      cursor_end: aware(61),
      window_end: aware(60),
      error_source: null,
    }),
    { action: "stop" },
  );
  assert.deepEqual(
    slots({
      phase: "slot_gate_second",
      limit_ok: false,
      error_source: null,
    }),
    { action: "stop" },
  );
});

test("space mismatch and unknown method refuse", () => {
  assert.throws(
    () =>
      dispatchOfficeScheduling({
        space_id: "sp1",
        method: "find_conflicts",
        params: { phase: "space", space_id: "sp2" },
      }),
    OfficeSchedulingCoreError,
  );
  assert.throws(
    () =>
      dispatchOfficeScheduling({
        space_id: "sp1",
        method: "nope",
        params: {},
      }),
    OfficeSchedulingCoreError,
  );
});
