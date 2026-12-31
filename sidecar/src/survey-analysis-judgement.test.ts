import assert from "node:assert/strict";
import test from "node:test";
import {
  dispatchSurveyAnalysis,
} from "./survey-analysis-judgement.ts";

function call(params: Record<string, unknown>, space = "space-a") {
  return dispatchSurveyAnalysis({
    space_id: space, method: "survey_analysis", params,
  });
}

const finite = (n: number) => ({ cls: "finite", text: String(n) });

function base(overrides: Record<string, unknown> = {}) {
  return {
    space_nonempty: true,
    questions_is_list: true,
    questions_len: 1,
    questions: [{
      is_dict: true, qid_nonempty: true, qid_seen: false,
      qtype_in_types: true, eq_choice: true,
      options_truthy: true, eq_scale: false,
      scale_parse_error: null, check_low: null, check_high: null,
    }],
    responses_is_list: true,
    responses_len: 3,
    min_sample_is_int: true,
    min_sample_text: "3",
    responses_all_dict: true,
    analysis: [{
      answered: 3, eq_choice_raw: true, eq_scale_raw: null,
      choice: { unique_count: 2, answers: [0, 0, 1],
                key_error_at: null },
      scale: null, text: null,
    }],
    ...overrides,
  };
}

test("gates refuse in legacy order", () => {
  assert.equal(call(base({ space_nonempty: false }),
    "global_legacy").action, "refuse_space");
  assert.equal(call(base({ questions_is_list: false,
    questions_len: null, questions: null })).action,
    "refuse_questions");
  assert.equal(call(base({ questions_len: 101 })).action,
    "refuse_questions");
  assert.equal(call(base({ responses_is_list: false,
    responses_len: null })).action, "refuse_responses");
  assert.equal(call(base({ min_sample_text: "0" })).action,
    "refuse_min_sample");
  assert.equal(call(base({ responses_all_dict: false })).action,
    "refuse_response_dict");
});

test("choice counts and python-rounded percents", () => {
  const verdict = call(base()) as {
    action: string;
    questions: Array<Record<string, unknown>>;
  };
  assert.equal(verdict.action, "ok");
  assert.deepEqual(verdict.questions[0].counts, [2, 1]);
  assert.deepEqual(verdict.questions[0].percents, [66.7, 33.3]);
  // 1/8 = 12.5 exactly; 3/8 = 37.5: half-even at 1 digit.
  const eighth = call(base({
    responses_len: 8,
    analysis: [{
      answered: 8, eq_choice_raw: true, eq_scale_raw: null,
      choice: { unique_count: 2,
                answers: [0, 1, 1, 1, 1, 1, 1, 1],
                key_error_at: null },
      scale: null, text: null,
    }],
  })) as { questions: Array<Record<string, unknown>> };
  assert.deepEqual(eighth.questions[0].percents, [12.5, 87.5]);
});

test("suppression and scale statistics", () => {
  const suppressed = call(base({
    analysis: [{
      answered: 2, eq_choice_raw: null, eq_scale_raw: null,
      choice: null, scale: null, text: null,
    }],
  })) as { questions: Array<Record<string, unknown>> };
  assert.equal(suppressed.questions[0].kind, "suppressed");

  const scale = call(base({
    questions: [{
      is_dict: true, qid_nonempty: true, qid_seen: false,
      qtype_in_types: true, eq_choice: false,
      options_truthy: null, eq_scale: true,
      scale_parse_error: false,
      check_low: finite(1), check_high: finite(5),
    }],
    analysis: [{
      answered: 4, eq_choice_raw: false, eq_scale_raw: true,
      choice: null, text: null,
      scale: {
        low: finite(1), high: finite(5),
        answers: [
          { kind: "int", low_le: true, le_high: true,
            value: finite(1) },
          { kind: "float", low_le: true, le_high: true,
            value: finite(2) },
          { kind: "bool", low_le: null, le_high: null,
            value: null },
          { kind: "int", low_le: true, le_high: false,
            value: null },
        ],
      },
    }],
  })) as { questions: Array<Record<string, unknown>> };
  assert.equal(scale.questions[0].kind, "scale");
  assert.equal(scale.questions[0].mean, "1.5");
  assert.equal(scale.questions[0].median, "1.5");
  assert.equal(scale.questions[0].invalid, 2);
});

test("text branch and space guard", () => {
  const text = call(base({
    analysis: [{
      answered: 3, eq_choice_raw: false, eq_scale_raw: false,
      choice: null, scale: null,
      text: { lengths: [10, 20, 30] },
    }],
  })) as { questions: Array<Record<string, unknown>> };
  assert.equal(text.questions[0].avg_chars, 20);
  assert.equal(text.questions[0].sample_count, 3);
  assert.throws(
    () => call(base({ survey_analysis_space_id: "other" })),
    /payload space does not match/);
  assert.throws(() => call(base(), "  "), /space_id is required/);
});
