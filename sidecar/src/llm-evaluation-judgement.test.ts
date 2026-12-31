import assert from "node:assert/strict";
import test from "node:test";

import { dispatchLlmEval } from "./llm-evaluation-judgement.ts";

function call(params: Record<string, unknown>, method = "validate") {
  return dispatchLlmEval({
    space_id: "sp-a", method, params,
  });
}

const head = (extra: Record<string, unknown> = {}) => ({
  metric_error: null, metric_match: 0,
  output_is_str: true, reference_is_str: true,
  import_error: null, import_failed: false,
  regex_error: null, regex_present: true,
  ...extra,
});

test("valid metric verdicts and dispatch index", () => {
  for (let metric = 0; metric <= 4; metric++) {
    const got = call(head({ metric_match: metric }));
    assert.equal(got.code, null);
    assert.equal(got.metric_match, metric);
  }
  assert.equal(
    call(head({ metric_match: 3, reference_is_str: false })).code,
    null);
});

test("head codes in old order", () => {
  assert.equal(
    call(head({ metric_match: -1, output_is_str: false })).code,
    "unsupported_metric");
  assert.equal(
    call(head({ output_is_str: false, reference_is_str: false })).code,
    "output_not_str");
  assert.equal(
    call(head({ reference_is_str: false, import_failed: true })).code,
    "reference_required");
  assert.equal(
    call(head({ metric_match: 4, import_failed: true,
      regex_present: false })).code,
    "opik_unavailable");
  assert.equal(
    call(head({ metric_match: 4, regex_present: false })).code,
    "regex_required");
  assert.equal(
    call(head({ metric_error: "metric_error" })).error,
    "metric_error");
});

test("finalize, record fields, space guard", () => {
  const fin = (extra: Record<string, unknown> = {}) => call({
    score_failed: false, value_error: null,
    value_is_nan: false, value_is_inf: false,
    name_error: null, name_present: true, reason_error: null,
    ...extra,
  }, "finalize");
  assert.equal(fin().use_name, true);
  assert.equal(fin({ name_present: false }).use_name, false);
  assert.equal(fin({ score_failed: true,
    value_is_nan: true }).code, "score_failed");
  assert.equal(fin({ value_is_inf: true,
    name_error: "name_error" }).code, "value_not_finite");
  const fields = call({
    dataset_error: null, dataset_length: 200,
    model_error: null, model_length: 5,
    actor_error: null, actor_length: 128,
  }, "record_fields");
  assert.deepEqual(fields.cuts, [128, 5, 128]);
  assert.equal(call(
    { space_error: null, space_nonempty: false },
    "require_space").code, "space_empty");
  assert.throws(() => call({ ...head(), space_id: "other" }), /space/);
});

import { unitHash } from "./llm-evaluation-judgement.ts";

test("negation narrowing: negated-only keyword does not score", () => {
  const fin = (extra: Record<string, unknown> = {}) => call({
    score_failed: false, value_error: null,
    value_is_nan: false, value_is_inf: false,
    name_error: null, name_present: true, reason_error: null,
    negation_applies: true, negation_error: null,
    negation_occurrences: [{ before: [], after: [] }],
    ...extra,
  }, "finalize");
  const occ = (before: string[], after: string[] = []) => ({
    before: before.map(unitHash), after: after.map(unitHash),
  });
  // Clean occurrence stands.
  assert.equal(fin().code, null);
  assert.equal(fin({
    negation_occurrences: [occ(["contact", "us", "on"])],
  }).code, null);
  // English / Chinese negation before and after.
  for (const o of [
    occ(["we", "do", "not", "use"]),
    occ(["no"]),
    occ(["我们没有".slice(2, 3)]),
    occ(["不", "含"]),
    occ([], ["不", "可", "用"]),
    occ([], ["is", "not"]),
    occ(["never"]),
    occ(["can't"]),
  ]) {
    assert.equal(
      fin({ negation_occurrences: [o] }).code, "negated_match");
  }
  // One clean occurrence rescues a negated one.
  assert.equal(fin({
    negation_occurrences: [occ(["not", "use"]), occ(["on"])],
  }).code, null);
  // "without approval" is the correct answer, not negation.
  assert.equal(fin({
    negation_occurrences: [occ(["delete", "without"])],
  }).code, null);
  // Benign pairs and distance beyond the window.
  for (const o of [
    occ(["not", "only"]), occ(["no", "doubt"]),
    occ(["非", "常"]), occ(["不", "错"]),
    occ(["特", "别"]), occ(["未", "来"]),
    occ(["not", "in", "any", "way"]),
  ]) {
    assert.equal(fin({ negation_occurrences: [o] }).code, null);
  }
  // Probe failures fail closed; not-applies keeps old verdict.
  assert.equal(fin({ negation_occurrences: [] }).code,
    "negation_probe_empty");
  assert.equal(fin({ negation_error: "negation_error" }).code,
    "negation_probe_failed");
  assert.equal(fin({
    negation_applies: false, negation_occurrences: [],
  }).code, null);
  // Hash parity pin (Python probe must produce these).
  assert.equal(unitHash("not"), 699505802);
  assert.equal(unitHash("不"), 2554765716);
});
