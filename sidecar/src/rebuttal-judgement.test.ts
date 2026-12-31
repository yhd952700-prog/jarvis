import assert from "node:assert/strict";
import test from "node:test";

import { dispatchRebuttal } from "./rebuttal-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchRebuttal({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, any>;
}

const num = (value: number) => ({ kind: "finite", value });

function riskFacts(over: Record<string, unknown> = {}) {
  return {
    text_error: false,
    delete_scope_hit: false,
    delete_hit: false,
    scope_word_hit: false,
    budget_present: false,
    budget_float_error: false,
    budget_value: null,
    budget_format_error: false,
    money: [],
    known_iter_error_index: -1,
    known: [],
    ...over,
  };
}

function conflictFacts(over: Record<string, unknown> = {}) {
  return {
    text_error: false,
    numbers_in_text: [],
    facts_iter_error_index: -1,
    facts: [],
    ...over,
  };
}

test("risk: delete scope and overspend first match win", () => {
  const verdict = judge("risk", riskFacts({
    delete_hit: true,
    scope_word_hit: true,
    budget_present: true,
    budget_value: num(5000),
    money: [
      { amount: num(3000), wan: false },
      { amount: num(1), wan: true },
      { amount: num(99999), wan: false },
    ],
    known: [
      { error: false, pattern_present: true, pattern_hit: true,
        why_error: false, why_present: false,
        alt_error: false, alt_present: true },
      { error: false, pattern_present: false, pattern_hit: false,
        why_error: false, why_present: false,
        alt_error: false, alt_present: false },
    ],
  }));
  assert.equal(verdict.source, "judged");
  assert.deepEqual(verdict.flags, [
    { kind: "delete_important" },
    { kind: "overspend", match_index: 1 },
    { kind: "known_wrong_path", entry_index: 0,
      detail_source: "default", alternative_source: "alternative" },
  ]);
});

test("risk: budget float error only with a money match", () => {
  const noMoney = judge("risk", riskFacts({
    budget_present: true, budget_float_error: true,
  }));
  assert.deepEqual(noMoney.flags, []);
  const withMoney = judge("risk", riskFacts({
    budget_present: true, budget_float_error: true,
    money: [{ amount: num(1), wan: false }],
  }));
  assert.equal(withMoney.source, "error");
  assert.equal(withMoney.fact, "budget_float");
});

test("conflict: numeric disjoint beats negation, first fact wins", () => {
  const verdict = judge("conflict", conflictFacts({
    numbers_in_text: ["8000"],
    facts: [
      { error: false, subject_present: true, subject_in_text: false,
        numbers_in_value: ["5000"], negation_hit: true,
        source_present: true },
      { error: false, subject_present: true, subject_in_text: true,
        numbers_in_value: ["5000"], negation_hit: true,
        source_present: false },
    ],
  }));
  assert.deepEqual(verdict.conflict, {
    fact_index: 1, kind: "numeric", source_present: false,
  });
  const shared = judge("conflict", conflictFacts({
    numbers_in_text: ["5000", "8000"],
    facts: [
      { error: false, subject_present: true, subject_in_text: true,
        numbers_in_value: ["5000"], negation_hit: false,
        source_present: true },
    ],
  }));
  assert.equal(shared.conflict, null);
});

test("evaluate: conflict priority over risk, else first risk flag", () => {
  const both = judge("evaluate", {
    text_error: false,
    conflict: conflictFacts({
      numbers_in_text: ["8000"],
      facts: [
        { error: false, subject_present: true, subject_in_text: true,
          numbers_in_value: ["5000"], negation_hit: false,
          source_present: true },
      ],
    }),
    risk: riskFacts({ delete_scope_hit: true }),
  });
  assert.equal(both.triggered, true);
  assert.equal(both.condition, "fact_conflict");
  const riskOnly = judge("evaluate", {
    text_error: false,
    conflict: conflictFacts(),
    risk: riskFacts({ delete_scope_hit: true }),
  });
  assert.equal(riskOnly.condition, "risk");
  assert.equal(riskOnly.flags[0].kind, "delete_important");
  const none = judge("evaluate", {
    text_error: false,
    conflict: conflictFacts(),
    risk: riskFacts(),
  });
  assert.equal(none.triggered, false);
  assert.equal(none.condition, "");
});

test("format: empty when not triggered, section selection", () => {
  const empty = judge("format", {
    triggered_error: false, triggered: false,
    explanation_error: true, reasons_error: true,
    evidence_error: true, alternative_error: true,
    reasons_present: true, evidence_present: true,
    evidence_is_no_evidence: false, alternative_present: true,
  });
  assert.equal(empty.empty, true);
  const full = judge("format", {
    triggered_error: false, triggered: true,
    explanation_error: false, reasons_error: false,
    evidence_error: false, alternative_error: false,
    reasons_present: true, evidence_present: true,
    evidence_is_no_evidence: true, alternative_present: false,
  });
  assert.deepEqual(
    [full.empty, full.show_reasons, full.show_evidence,
     full.show_alternative],
    [false, true, false, false],
  );
});

test("group: sourced side wins, equal sourcing unresolved", () => {
  const item = (over: Record<string, unknown>) => ({
    subject_error: false, subject_present: true, subject_group: 0,
    value_error: false, value_present: true, value_group: 0,
    sources_error: false, sources_present: false,
    bot_error: false, winner_value_error: false,
    ...over,
  });
  const verdict = judge("group", {
    construction_error: false,
    items: [
      item({ value_group: 0, sources_present: true }),
      item({ value_group: 1 }),
      item({ value_group: 2 }),
    ],
  });
  assert.deepEqual(verdict.rebuttals, [
    { winner: 0, loser: 1 },
    { winner: 0, loser: 2 },
  ]);
  assert.deepEqual(verdict.unresolved, [{ first: 1, second: 2 }]);
  assert.equal(verdict.conclusion_kind, "rebuttals");
  const quiet = judge("group", {
    construction_error: false,
    items: [item({}), item({})],
  });
  assert.equal(quiet.conclusion_kind, "none");
});

test("group: subject error replays in pair order", () => {
  const item = (over: Record<string, unknown>) => ({
    subject_error: false, subject_present: true, subject_group: 0,
    value_error: false, value_present: true, value_group: 0,
    sources_error: false, sources_present: false,
    bot_error: false, winner_value_error: false,
    ...over,
  });
  const verdict = judge("group", {
    construction_error: false,
    items: [
      item({ subject_present: false, subject_group: -1 }),
      item({ subject_error: true }),
    ],
  });
  // First item has no subject, so the pair loop never reaches the
  // second item as a pair partner; its own i-loop turn replays.
  assert.equal(verdict.source, "error");
  assert.equal(verdict.fact, "subject");
  assert.equal(verdict.index, 1);
});

test("space claim mismatch refused, unknown method refused", () => {
  assert.throws(
    () => dispatchRebuttal({
      space_id: "global_legacy",
      method: "risk",
      params: { space_id: "other-space" },
    }),
    /space/,
  );
  assert.throws(
    () => dispatchRebuttal({
      space_id: "global_legacy",
      method: "nope",
      params: {},
    }),
    /unknown rebuttal method/,
  );
});
