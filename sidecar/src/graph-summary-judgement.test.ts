import assert from "node:assert/strict";
import test from "node:test";
import {
  dispatchGraphSummary,
} from "./graph-summary-judgement.ts";

function call(params: Record<string, unknown>, space = "space-a") {
  return dispatchGraphSummary({
    space_id: space, method: "graph_summary", params,
  });
}

test("gate phases refuse in legacy order shapes", () => {
  assert.equal(call(
    { phase: "space", space_is_str: true, space_blank: true },
    "global_legacy",
  ).action, "refuse_space");
  assert.equal(call(
    { phase: "space", space_is_str: false, space_blank: true },
    "global_legacy",
  ).action, "refuse_space");
  assert.equal(call({
    phase: "space", space_is_str: true, space_blank: false,
  }).action, "space_ok");
  assert.equal(call({ phase: "graph_gate", at_ok: false }).action,
    "refuse_at");
  assert.equal(call({
    phase: "summary_gate", cap_is_bool: true, cap_is_int: true,
    cap_lt_zero: null, cap_eq_zero: null,
  }).action, "refuse_cap");
  assert.equal(call({
    phase: "summary_gate", cap_is_bool: false, cap_is_int: true,
    cap_lt_zero: false, cap_eq_zero: true,
  }).action, "refuse_cap_positive");
  assert.equal(call({
    phase: "plan_gate", now_present: true, now_ok: false,
  }).action, "refuse_now");
});

const baseRow = {
  is_dict: true, tag_present: false, tag_eq_space: null,
  entry_index: 0,
};

test("graph drops foreign and classifies window", () => {
  const verdict = call({
    phase: "graph",
    items_is_list: true,
    rows: [
      {
        ...baseRow, missing_field: -1, from_ok: true,
        to_present: true, to_ok: true, end_lt_start: false,
        start_le_moment: true, moment_lt_end: true,
      },
      {
        ...baseRow, entry_index: 1, missing_field: -1,
        from_ok: true, to_present: false, to_ok: false,
        end_lt_start: false, start_le_moment: false,
        moment_lt_end: null,
      },
      {
        ...baseRow, entry_index: 2, tag_present: true,
        tag_eq_space: false,
      },
    ],
  });
  assert.deepEqual(verdict.active, [0]);
  assert.deepEqual(verdict.expired, [1]);
  assert.equal(verdict.dropped_cross_space, 1);
  assert.equal(call({
    phase: "graph", items_is_list: true,
    rows: [{ ...baseRow, missing_field: 2 }],
  }).action, "refuse_field");
});

test("summary ranks by frequency and slices python-style", () => {
  const verdict = call({
    phase: "summary",
    items_is_list: true,
    rows: [
      {
        ...baseRow, valid: true, word_count: 2,
        word_counts: [[0, 1], [1, 1]],
      },
      {
        ...baseRow, entry_index: 1, valid: true, word_count: 2,
        word_counts: [[0, 2]],
      },
      {
        ...baseRow, entry_index: 2, valid: true, word_count: 1,
        word_counts: [[2, 1]],
      },
    ],
  });
  assert.deepEqual(verdict.ranked, [0, 1, 2]);
  assert.deepEqual(call({
    phase: "summary_slice", cap_index_text: "-1",
    ranked: verdict.ranked,
  }).chosen, [0, 1]);
  assert.equal(call({
    phase: "summary", items_is_list: true, rows: [],
  }).action, "refuse_sentences_required");
});

test("plan groups duplicates and lists expired", () => {
  const verdict = call({
    phase: "plan",
    items_is_list: true,
    rows: [
      {
        ...baseRow, valid: true, norm_id: 0,
        expires_present: false, expires_ok: false,
        expires_le_moment: null,
      },
      {
        ...baseRow, entry_index: 1, valid: true, norm_id: 0,
        expires_present: true, expires_ok: true,
        expires_le_moment: true,
      },
      {
        ...baseRow, entry_index: 2, valid: true, norm_id: 1,
        expires_present: true, expires_ok: true,
        expires_le_moment: false,
      },
    ],
  });
  assert.deepEqual(verdict.duplicate_groups, [[0, 1]]);
  assert.deepEqual(verdict.expired, [1]);
});

test("space mismatch and bad facts fail closed", () => {
  assert.throws(() => call(
    { phase: "space", space_is_str: true, space_blank: false,
      space_id: "space-b" },
  ));
  assert.throws(() => call({ phase: "nope" }));
  assert.throws(() => call({
    phase: "summary_slice", cap_index_text: "x", ranked: [],
  }));
});
