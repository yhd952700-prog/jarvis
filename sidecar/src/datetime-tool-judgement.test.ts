import assert from "node:assert/strict";
import test from "node:test";

import {
  DatetimeToolCoreError,
  dispatchDatetimeTool,
} from "./datetime-tool-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchDatetimeTool({
    space_id: "global_legacy",
    method: "datetime_tool_judgement",
    params,
  });
}

test("dispatch: old elif order, first match wins, else unknown", () => {
  assert.deepEqual(call({ phase: "dispatch", eq: [true] }), {
    action: "now",
  });
  assert.deepEqual(
    call({ phase: "dispatch", eq: [false, true, true] }),
    { action: "format" },
  );
  assert.deepEqual(
    call({ phase: "dispatch", eq: [false, false, true] }),
    { action: "add_days" },
  );
  assert.deepEqual(
    call({ phase: "dispatch", eq: [false, false, false, true] }),
    { action: "diff" },
  );
  assert.deepEqual(
    call({
      phase: "dispatch",
      eq: [false, false, false, false, true],
    }),
    { action: "parse" },
  );
  assert.deepEqual(
    call({
      phase: "dispatch",
      eq: [false, false, false, false, false],
    }),
    { action: "unknown" },
  );
  assert.deepEqual(call({ phase: "dispatch", eq: [] }), {
    action: "unknown",
  });
  assert.deepEqual(
    call({ phase: "dispatch", error_source: "eq_2", eq: [true] }),
    { action: "raise", source: "eq_2" },
  );
});

test("gate: missing date use-now vs required errors", () => {
  assert.deepEqual(
    call({ phase: "gate", operation: "format", date_present: false }),
    { action: "use_now" },
  );
  assert.deepEqual(
    call({ phase: "gate", operation: "format", date_present: true }),
    { action: "parse_date" },
  );
  assert.deepEqual(
    call({
      phase: "gate",
      operation: "add_days",
      date_present: false,
    }),
    { action: "use_now" },
  );
  assert.deepEqual(
    call({
      phase: "gate",
      operation: "diff",
      date_present: true,
      date2_present: true,
    }),
    { action: "proceed" },
  );
  assert.deepEqual(
    call({
      phase: "gate",
      operation: "diff",
      date_present: true,
      date2_present: false,
    }),
    { action: "diff_required" },
  );
  assert.deepEqual(
    call({ phase: "gate", operation: "diff", date_present: false }),
    { action: "diff_required" },
  );
  assert.deepEqual(
    call({ phase: "gate", operation: "parse", date_present: false }),
    { action: "parse_required" },
  );
  assert.deepEqual(
    call({ phase: "gate", operation: "parse", date_present: true }),
    { action: "proceed" },
  );
  assert.deepEqual(
    call({
      phase: "gate",
      operation: "diff",
      error_source: "date2_probe",
    }),
    { action: "raise", source: "date2_probe" },
  );
});

test("direction: diff.days sign only, same-day is same", () => {
  assert.deepEqual(call({ phase: "direction", diff_days: 2 }), {
    action: "after",
  });
  assert.deepEqual(call({ phase: "direction", diff_days: -1 }), {
    action: "before",
  });
  assert.deepEqual(call({ phase: "direction", diff_days: 0 }), {
    action: "same",
  });
});

test("space guard and bad phase/method refuse", () => {
  assert.throws(
    () =>
      dispatchDatetimeTool({
        space_id: "global_legacy",
        method: "datetime_tool_judgement",
        params: { phase: "dispatch", space_id: "other" },
      }),
    DatetimeToolCoreError,
  );
  assert.throws(
    () =>
      dispatchDatetimeTool({
        space_id: "global_legacy",
        method: "datetime_tool_judgement",
        params: {
          phase: "dispatch",
          datetime_tool_space_id: "other",
        },
      }),
    DatetimeToolCoreError,
  );
  assert.throws(() => call({ phase: "nope" }), DatetimeToolCoreError);
  assert.throws(
    () =>
      dispatchDatetimeTool({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    DatetimeToolCoreError,
  );
  assert.throws(
    () =>
      dispatchDatetimeTool({
        method: "datetime_tool_judgement",
        params: { phase: "dispatch" },
      }),
    DatetimeToolCoreError,
  );
});
