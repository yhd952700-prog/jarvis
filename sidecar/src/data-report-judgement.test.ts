import assert from "node:assert/strict";
import test from "node:test";

import {
  DataReportCoreError,
  dispatchDataReport,
} from "./data-report-judgement.ts";

// Facts mirror the Python adapter: probe outcomes,
// format / cell classes and numeric facts only.
// Space, title, column names and row text never
// cross IPC.
function call(params: Record<string, unknown>) {
  return dispatchDataReport({
    space_id: "sp1",
    method: "render_report",
    params,
  });
}

test("space, format and shape gates refuse in legacy order", () => {
  assert.deepEqual(
    call({ phase: "space", space_kind: "blank", error_source: null }),
    { action: "refuse_space" },
  );
  assert.deepEqual(
    call({ phase: "space", space_kind: "ok", error_source: "p" }),
    { action: "raise", source: "p" },
  );
  assert.deepEqual(
    call({ phase: "fmt", member: false, fmt_class: "other", error_source: null }),
    { action: "refuse_fmt" },
  );
  assert.deepEqual(
    call({ phase: "fmt", member: true, fmt_class: "csv", error_source: null }),
    { action: "proceed", fmt_class: "csv" },
  );
  assert.deepEqual(
    call({ phase: "columns_shape", truthy: false, length: 0, error_source: null }),
    { action: "refuse_columns" },
  );
  assert.deepEqual(
    call({ phase: "columns_shape", truthy: true, length: 51, error_source: null }),
    { action: "refuse_columns" },
  );
  assert.deepEqual(
    call({ phase: "columns_shape", truthy: true, length: 50, error_source: null }),
    { action: "proceed" },
  );
  assert.deepEqual(
    call({ phase: "rows_shape", is_list: false, length: null, error_source: null }),
    { action: "refuse_rows" },
  );
  assert.deepEqual(
    call({ phase: "rows_shape", is_list: true, length: 5001, error_source: null }),
    { action: "refuse_rows" },
  );
  assert.deepEqual(
    call({ phase: "rows_shape", is_list: true, length: 5000, error_source: null }),
    { action: "proceed" },
  );
});

test("row, title and csv-cell verdicts", () => {
  assert.deepEqual(
    call({ phase: "row", is_dict: false, unknown_count: null, error_source: null }),
    { action: "refuse_row_dict" },
  );
  assert.deepEqual(
    call({ phase: "row", is_dict: true, unknown_count: 1, error_source: null }),
    { action: "refuse_unknown" },
  );
  assert.deepEqual(
    call({ phase: "row", is_dict: true, unknown_count: 0, error_source: null }),
    { action: "proceed" },
  );
  assert.deepEqual(
    call({ phase: "title", empty: true, error_source: null }),
    { action: "use_default_title" },
  );
  assert.deepEqual(
    call({ phase: "title", empty: false, error_source: null }),
    { action: "use_title" },
  );
  assert.deepEqual(
    call({
      phase: "csv_cells",
      classes: ["eq", "plus", "minus", "at", "tab", "cr", "other", "empty"],
      error_source: null,
    }),
    { action: "csv_prefixes", prefixes: [true, true, true, true, true, true, false, false] },
  );
});

test("summary selection and aggregates keep Python semantics", () => {
  const int = (value: string) => ({ kind: "int", value, special: null });
  const float = (value: number | null, special: string | null = null) =>
    ({ kind: "float", value, special });
  assert.deepEqual(
    call({
      phase: "summary_column", row_count: 2, error_source: null,
      cells: [int("10"), float(20)],
    }),
    {
      action: "summary",
      summary: {
        count: 2,
        sum: float(30), avg: float(15),
        min: float(10), max: float(20),
      },
    },
  );
  // bool / text cells break the all-numeric rule.
  assert.deepEqual(
    call({
      phase: "summary_column", row_count: 2, error_source: null,
      cells: [int("1"), { kind: "bool", value: 1, special: null }],
    }),
    { action: "no_summary" },
  );
  assert.deepEqual(
    call({
      phase: "summary_column", row_count: 0, error_source: null,
      cells: [],
    }),
    { action: "no_summary" },
  );
  // NaN keeps Python min/max order semantics.
  const nan = call({
    phase: "summary_column", row_count: 2, error_source: null,
    cells: [float(null, "nan"), float(1)],
  }) as { summary: Record<string, { special: string | null; value: unknown }> };
  assert.equal(nan.summary.sum.special, "nan");
  assert.equal(nan.summary.min.special, "nan");
  assert.equal(nan.summary.max.special, "nan");
  // Huge int float conversion overflows like Python.
  assert.deepEqual(
    call({
      phase: "summary_column", row_count: 1, error_source: null,
      cells: [int("1" + "0".repeat(400))],
    }),
    { action: "raise_overflow", op: "int_to_float" },
  );
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () => dispatchDataReport({
      space_id: "sp1", method: "render_report",
      params: { phase: "space", space_kind: "ok", error_source: null, space_id: "sp2" },
    }),
    (error: unknown) => error instanceof DataReportCoreError
      && error.reason === "space_mismatch",
  );
  assert.throws(
    () => dispatchDataReport({ space_id: "sp1", method: "nope", params: {} }),
    (error: unknown) => error instanceof DataReportCoreError
      && error.reason === "unknown_method",
  );
});
