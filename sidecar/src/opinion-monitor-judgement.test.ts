import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchOpinionMonitor,
  OpinionMonitorCoreError,
} from "./opinion-monitor-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchOpinionMonitor({
    space_id: "global_legacy",
    method: "opinion_monitor",
    params,
  });
}

test("space gate and ledger classification", () => {
  assert.deepEqual(call({ phase: "space_gate", stripped_len: 0 }),
    { action: "raise_space" });
  assert.deepEqual(call({ phase: "space_gate", stripped_len: 3 }),
    { action: "ok" });
  const actions = ["empty", "raise_unreadable", "raise_json",
    "raise_root", "raise_rules", "ok"];
  actions.forEach((action, code) => {
    assert.deepEqual(call({ phase: "ledger", shape_code: code }),
      { action });
  });
  assert.throws(() => call({ phase: "ledger", shape_code: 9 }),
    OpinionMonitorCoreError);
});

test("add rule gate and truncation", () => {
  assert.deepEqual(
    call({ phase: "add_rule", word_count: 0, name_len: 5 }),
    { action: "raise_no_keywords" });
  assert.deepEqual(
    call({ phase: "add_rule", word_count: 25, name_len: 100 }),
    { action: "ok", name_len: 80, keyword_count: 20 });
  assert.deepEqual(
    call({ phase: "add_rule", word_count: 2, name_len: 3 }),
    { action: "ok", name_len: 3, keyword_count: 2 });
});

test("list delete report selection", () => {
  assert.deepEqual(
    call({ phase: "list_rules", matches: [true, false, true] }),
    { action: "ok", include: [0, 2] });
  assert.deepEqual(call({
    phase: "delete_rule",
    rows: [
      { id_eq: true, space_eq: true },
      { id_eq: true, space_eq: false },
      { id_eq: false, space_eq: true },
    ],
  }), { action: "ok", keep: [1, 2], found: true });
  assert.deepEqual(call({
    phase: "delete_rule",
    rows: [{ id_eq: false, space_eq: false }],
  }), { action: "ok", keep: [0], found: false });
  assert.deepEqual(
    call({ phase: "report_rule", matches: [false, true, true] }),
    { action: "ok", rule_index: 1 });
  assert.deepEqual(
    call({ phase: "report_rule", matches: [false] }),
    { action: "raise_no_rule" });
});

test("sentiment scoring and label band", () => {
  assert.deepEqual(call({
    phase: "sentiment",
    pos_en: 0, pos_zh: 0, neg_en: 0, neg_zh: 0,
  }), {
    action: "ok", score: 0, label: "neutral",
    pos_hits: 0, neg_hits: 0,
  });
  // 4 pos / 3 neg -> 1/7 = 0.143, inside the band.
  assert.deepEqual(call({
    phase: "sentiment",
    pos_en: 3, pos_zh: 1, neg_en: 2, neg_zh: 1,
  }), {
    action: "ok", score: 0.143, label: "neutral",
    pos_hits: 4, neg_hits: 3,
  });
  // 3 pos / 2 neg -> 0.2, positive.
  assert.equal(call({
    phase: "sentiment",
    pos_en: 3, pos_zh: 0, neg_en: 2, neg_zh: 0,
  }).label, "positive");
  assert.equal(call({
    phase: "sentiment",
    pos_en: 0, pos_zh: 0, neg_en: 1, neg_zh: 1,
  }).score, -1);
});

test("analyze aggregation keeps duplicate keyword positions", () => {
  const verdict = call({
    phase: "analyze",
    word_count: 3,
    entries: [
      {
        matched: [true, false, true],
        pos_en: 2, pos_zh: 0, neg_en: 0, neg_zh: 0,
      },
      {
        matched: [false, false, false],
        pos_en: 0, pos_zh: 0, neg_en: 3, neg_zh: 0,
      },
      {
        matched: [false, true, false],
        pos_en: 0, pos_zh: 0, neg_en: 1, neg_zh: 0,
      },
    ],
  });
  assert.equal(verdict.hit_count, 2);
  assert.deepEqual(verdict.sentiment_counts,
    { positive: 1, negative: 1, neutral: 0 });
  const hits = verdict.hits as Array<Record<string, unknown>>;
  assert.deepEqual(hits[0].matched_indices, [0, 2]);
  assert.equal(hits[1].entry_index, 2);
});

test("surge verdict incl. previous floor and nan code", () => {
  assert.deepEqual(call({
    phase: "surge", current: 10, previous: 5,
    factor: 2.0, minimum: 5,
  }), { action: "ok", surge: true });
  assert.deepEqual(call({
    phase: "surge", current: 9, previous: 5,
    factor: 2.0, minimum: 5,
  }), { action: "ok", surge: false });
  // previous 0 floors to 1: 5 >= 1 * 2 and >= minimum.
  assert.deepEqual(call({
    phase: "surge", current: 5, previous: 0,
    factor: 2.0, minimum: 5,
  }), { action: "ok", surge: true });
  assert.deepEqual(call({
    phase: "surge", current: "nan", previous: 0,
    factor: 2.0, minimum: 5,
  }), { action: "ok", surge: false });
  assert.throws(() => call({
    phase: "surge", current: 9007199254740993, previous: 0,
    factor: 2.0, minimum: 5,
  }), OpinionMonitorCoreError);
});

test("space mismatch refused", () => {
  assert.throws(() => dispatchOpinionMonitor({
    space_id: "space-a",
    method: "opinion_monitor",
    params: { phase: "space_gate", stripped_len: 1, space_id: "space-b" },
  }), OpinionMonitorCoreError);
});
