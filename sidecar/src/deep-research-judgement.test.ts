import assert from "node:assert/strict";
import test from "node:test";
import { dispatchDeepResearch } from "./deep-research-judgement.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchDeepResearch({
    space_id: "global_legacy", method, params,
  });
}

test("plan: decompose dedupe cap and clamps", () => {
  const out = call("plan_research", {
    question_present: true,
    explicit: false,
    candidates: [
      { key: 0, length: 9 },
      { key: 1, length: 3 },
      { key: 1, length: 3 },
      { key: 2, length: 1 },
      { key: 3, length: 2 },
      { key: 4, length: 2 },
      { key: 5, length: 2 },
    ],
    rounds: { kind: "ok", value: "99" },
    limit: { kind: "type_value_error" },
  });
  assert.deepEqual(out.selected, [0, 1, 4, 5]);
  assert.equal(out.rounds_wanted, 3);
  assert.equal(out.limit, 6);
  assert.equal(out.error_kind, null);
});

test("plan: explicit eligibility and overflow", () => {
  const out = call("plan_research", {
    question_present: false,
    explicit: true,
    candidates: [
      { key: -1, length: 0 },
      { key: 0, length: 0 },
      { key: 1, length: 1 },
    ],
    rounds: { kind: "overflow" },
    limit: { kind: "ok", value: "-5" },
  });
  assert.deepEqual(out.selected, [2]);
  assert.equal(out.error_kind, "overflow");
});

test("followups: ranking, exclusion, first not contained", () => {
  const word = (code: number, rank: number, extra = {}) => ({
    code, rank, is_digit: false, is_stopword: false,
    contained: false, ...extra,
  });
  const out = call("pick_followups", {
    gate_applies: true, rounds_wanted: 2,
    source_count: 3,
    limit: 3,
    groups: [{
      words: [
        word(0, 2), word(1, 0), word(0, 2), word(2, 1),
        word(3, 3, { is_stopword: true }),
        word(4, 4, { is_digit: true }),
        word(1, 0, { contained: true }),
      ],
    }],
  });
  assert.equal(out.run_round2, true);
  // counts: code0=2, code1=2, code2=1; rank breaks tie code1 first
  // but contained, so selection is code0.
  assert.deepEqual(out.groups, [{ ranked: [1, 0, 2], selected: 0 }]);
});

test("followups: round2 gate and negative limit slice", () => {
  const word = (code: number, rank: number) => ({
    code, rank, is_digit: false, is_stopword: false,
    contained: false,
  });
  const gated = call("pick_followups", {
    gate_applies: true, rounds_wanted: 1, source_count: 5, limit: 3,
    groups: [{ words: [word(0, 0)] }],
  });
  assert.equal(gated.run_round2, false);
  assert.deepEqual(gated.groups, [{ ranked: [], selected: -1 }]);
  const sliced = call("pick_followups", {
    gate_applies: true, rounds_wanted: 2, source_count: 1, limit: -1,
    groups: [{ words: [word(0, 0), word(1, 1), word(2, 2)] }],
  });
  assert.deepEqual(sliced.groups, [{ ranked: [0, 1], selected: 0 }]);
});

test("collect, deep read limit, finalize, space guard", () => {
  const collected = call("collect_sources", {
    existing: [0, 1], found: [1], items: [1, 2, 2, 3, 0],
  });
  assert.deepEqual(collected.insert_indices, [1, 3]);
  assert.deepEqual(collected.found_append, [2, 3, 0]);
  assert.equal(collected.count, 5);
  assert.equal(call("deep_read_limit", {
    value: { kind: "ok", value: "-2" },
  }).limit, 0);
  assert.equal(call("deep_read_limit", {
    value: { kind: "error", error_kind: "value" },
  }).error_kind, "value");
  const fin = call("judge_finalize", {
    found_counts: [2, 0, 1], source_count: 0, error_count: 2,
    round_counts: [[2, 1], []],
  });
  assert.equal(fin.ok, false);
  assert.equal(fin.error_kind, "joined");
  assert.deepEqual(fin.unconfirmed, [1]);
  assert.deepEqual(fin.round_totals, [3, 0]);
  assert.throws(
    () => dispatchDeepResearch({
      space_id: "global_legacy", method: "judge_finalize",
      params: { space_id: "other" },
    }),
    /space/,
  );
});
