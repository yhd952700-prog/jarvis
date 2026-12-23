import assert from "node:assert/strict";
import test from "node:test";
import {
  dispatchTextTable,
} from "./text-table-judgement.ts";

function call(
  params: Record<string, unknown>, space = "global_legacy",
) {
  return dispatchTextTable({
    space_id: space, method: "text_table", params,
  });
}

const tableOk = {
  phase: "table", headers_truthy: true, rule_in: true,
  max_is_none: true, max_is_int: null, max_lt_one: null,
  separator_kind: "str", separator_classes: "KK",
  separator_truthy: true,
  head_classes: ["KK", "K"], body_classes: [["KWX", "KK"]],
};

test("table gates refuse in legacy order", () => {
  assert.equal(call(
    { phase: "table", headers_truthy: false },
  ).action, "refuse_empty");
  assert.equal(call(
    { ...tableOk, rule_in: false },
  ).action, "refuse_rule");
  assert.equal(call({
    ...tableOk, max_is_none: false, max_is_int: false,
    max_lt_one: null,
  }).action, "refuse_max");
  assert.equal(call({
    ...tableOk, max_is_none: false, max_is_int: true,
    max_lt_one: true,
  }).action, "refuse_max");
  assert.equal(call(
    { ...tableOk, separator_classes: "KX" },
  ).action, "refuse_separator");
  assert.equal(call(
    { ...tableOk, separator_kind: "other" },
  ).action, "refuse_separator");
  assert.equal(call(
    { ...tableOk, separator_truthy: false, separator_classes: "" },
  ).action, "refuse_separator");
  const ragged = call({
    ...tableOk, body_classes: [["K", "K"], ["K"]],
  });
  assert.equal(ragged.action, "refuse_ragged");
  assert.equal(ragged.row_index, 1);
});

test("sanitize actions map character classes", () => {
  const verdict = call(tableOk);
  assert.equal(verdict.action, "table_ok");
  assert.deepEqual(verdict.head_actions, ["KK", "K"]);
  assert.deepEqual(verdict.body_actions, [["KSR", "KK"]]);
});

test("widths take column max then cap", () => {
  assert.deepEqual(call({
    phase: "widths",
    column_cell_lens: [[4, 2, 6], [1, 3]],
    max_text: null, cap_lt_widths: [null, null],
  }).widths, [6, 3]);
  assert.deepEqual(call({
    phase: "widths",
    column_cell_lens: [[4, 2, 6], [1, 3]],
    max_text: "3", cap_lt_widths: [true, false],
  }).widths, [3, 3]);
  assert.deepEqual(call({
    phase: "widths", column_cell_lens: [], max_text: null,
    cap_lt_widths: [],
  }).widths, []);
  assert.deepEqual(call({
    phase: "widths", column_cell_lens: [[0]], max_text: "1",
    cap_lt_widths: [false],
  }).widths, [0]);
});

test("rule line mode follows equality fact", () => {
  assert.equal(call({
    phase: "rule_line", rule_eq_columns: true,
    header_line_len: null,
  }).action, "rule_columns");
  const full = call({
    phase: "rule_line", rule_eq_columns: false,
    header_line_len: 13,
  });
  assert.equal(full.action, "rule_full");
  assert.equal(full.rule_width, 13);
});

test("record keys union in first-seen order", () => {
  assert.equal(call({
    phase: "record_keys", records_truthy: false, records: [],
  }).action, "record_empty");
  const nonMapping = call({
    phase: "record_keys", records_truthy: true,
    records: [
      { is_mapping: true, key_seen: [false] },
      { is_mapping: false, key_seen: null },
    ],
  });
  assert.equal(nonMapping.action, "refuse_non_mapping");
  assert.equal(nonMapping.record_index, 1);
  assert.equal(call({
    phase: "record_keys", records_truthy: true,
    records: [{ is_mapping: true, key_seen: [] }],
  }).action, "refuse_no_keys");
  const ok = call({
    phase: "record_keys", records_truthy: true,
    records: [
      { is_mapping: true, key_seen: [false, false] },
      { is_mapping: true, key_seen: [true, false] },
    ],
  });
  assert.equal(ok.action, "record_ok");
  assert.deepEqual(ok.selected, [
    { record_index: 0, key_index: 0 },
    { record_index: 0, key_index: 1 },
    { record_index: 1, key_index: 1 },
  ]);
});

test("bad facts and space guard fail closed", () => {
  assert.throws(
    () => call({ phase: "nope" }), /unknown text table phase/);
  assert.throws(
    () => call({ ...tableOk, head_classes: ["KZ"] }),
    /not class codes/);
  assert.throws(
    () => call({ ...tableOk, space_id: "other" }),
    /does not match envelope/);
  assert.throws(
    () => dispatchTextTable({
      space_id: "", method: "text_table", params: tableOk,
    }),
    /space_id is required/);
});
