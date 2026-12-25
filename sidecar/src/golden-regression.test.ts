import assert from "node:assert/strict";
import test from "node:test";

import { dispatchGoldenRegression } from "./golden-regression.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchGoldenRegression({ space_id: "global_legacy", method, params });
}
const num = (value: number) => ({ kind: "number", value });
const caseFact = (over: Record<string, unknown> = {}) => ({
  id_empty: false,
  id_unhashable: false,
  id_group: 0,
  metric: { kind: "text", text: "equals" },
  regex_present: false,
  reference_none: false,
  weight: num(1),
  threshold: num(1),
  ...over,
});
const eight = () =>
  Array.from({ length: 8 }, (_, i) => caseFact({ id_group: i }));

test("validate_cases: count, dup, metric, needs, weight, threshold order", () => {
  assert.deepEqual(call("validate_cases", { cases: eight().slice(0, 7) }), {
    ok: false, reason: "too_few", index: null,
  });
  assert.deepEqual(call("validate_cases", { cases: eight() }), {
    ok: true, reason: null, index: null,
  });
  const dup = eight(); dup[3] = caseFact({ id_group: 1 });
  assert.deepEqual(call("validate_cases", { cases: dup }), {
    ok: false, reason: "duplicate_or_empty_id", index: 3,
  });
  const badMetric = eight();
  badMetric[0] = caseFact({ metric: { kind: "text", text: "bogus" } });
  assert.equal(call("validate_cases", { cases: badMetric }).reason,
    "unsupported_metric");
  const regex = eight();
  regex[0] = caseFact({ metric: { kind: "text", text: "regex" } });
  assert.equal(call("validate_cases", { cases: regex }).reason,
    "regex_needs_regex");
  const ref = eight(); ref[0] = caseFact({ reference_none: true });
  assert.equal(call("validate_cases", { cases: ref }).reason,
    "metric_needs_reference");
  const weight = eight(); weight[0] = caseFact({ weight: num(0) });
  assert.equal(call("validate_cases", { cases: weight }).reason,
    "weight_not_positive");
  const thr = eight(); thr[0] = caseFact({ threshold: num(1.5) });
  assert.equal(call("validate_cases", { cases: thr }).reason,
    "threshold_outside");
});

test("status: baseline type, blocked recompute, reasons source", () => {
  const base = {
    must_pass: [true, false, true],
    baseline_kind: "dict",
    baseline_present: true,
    baseline_score: num(0.9),
    last_kind: "dict",
    last_score_is_none: false,
    last_score: num(0.95),
    tolerance: num(0.02),
    last_blocked: false,
    per_case: [{ must_pass: true, passed_true: true }],
    reasons_kind: "list",
    reason_is_no_baseline: [true],
  };
  assert.deepEqual(call("status", base), {
    cases: 3, must_pass_cases: 2, baseline_score: { kind: "number", value: 0.9 },
    baseline_set: true, blocked: false, integrity_code: null,
    reasons_source: "last",
  });
  // Present-but-invalid baseline (string/bool/NaN/out-of-range)
  // blocks; it must not degrade to no-baseline.
  for (const bad of [{ kind: "other" }, { kind: "bool", value: false },
                     { kind: "special", special: "nan" }, num(-1),
                     num(1.5)]) {
    const v = call("status", { ...base, baseline_score: bad });
    assert.equal(v.blocked, true);
    assert.equal(v.integrity_code, "baseline_invalid");
    assert.deepEqual(v.baseline_score, { kind: "none" });
  }
  // Cleared reasons cannot hide a regressed / blocked last run.
  assert.equal(call("status", {
    ...base, last_score: num(0), reason_is_no_baseline: [],
  }).integrity_code, "regression");
  assert.equal(call("status", {
    ...base, last_blocked: true, reason_is_no_baseline: [],
  }).blocked, true);
  assert.equal(call("status", {
    ...base, reason_is_no_baseline: [],
    per_case: [{ must_pass: true, passed_true: false }],
  }).integrity_code, "must_pass_failed");
});

test("run: weighted, must-pass, regression, no-baseline order", () => {
  const rows = [
    { value: num(1), weight: num(2), threshold: num(1), must_pass: true },
    { value: num(0), weight: num(1), threshold: num(1), must_pass: true },
    { value: num(0.5), weight: num(1), threshold: num(0.5), must_pass: false },
  ];
  const verdict = call("run", {
    state: "ok", rows, baseline_score: num(0.9), tolerance: num(0.02),
    failure_index: null, missing_indices: [],
  });
  assert.deepEqual(verdict.score, { kind: "number", value: 0.625 });
  assert.deepEqual(verdict.passed, [true, false, true]);
  assert.deepEqual(verdict.must_failed_indices, [1]);
  assert.deepEqual(verdict.reason_codes,
    ["must_pass_failed", "regression"]);
  assert.equal(verdict.blocked, true);
  assert.equal(verdict.eligible, false);
  const noBase = call("run", {
    state: "ok", rows: rows.slice(0, 1),
    baseline_score: { kind: "other" }, tolerance: num(0.02),
    failure_index: null, missing_indices: [],
  });
  assert.deepEqual(noBase.reason_codes, ["no_baseline"]);
  assert.equal(noBase.eligible, true);
});

test("validate_score / provider / set_baseline / space guard", () => {
  assert.deepEqual(call("validate_score", { value: num(0.5) }),
    { valid: true });
  assert.deepEqual(call("validate_score",
    { value: { kind: "bool", value: true } }), { valid: false });
  assert.deepEqual(call("validate_score",
    { value: { kind: "special", special: "nan" } }), { valid: false });
  assert.deepEqual(call("provider",
    { present: true, mock_in_type_name: true }), { ok: false });
  assert.deepEqual(call("set_baseline", {
    eligible_is_true: true, score: num(0.5),
  }), { ok: true });
  assert.deepEqual(call("set_baseline", {
    eligible_is_true: false, score: num(0.5),
  }), { ok: false });
  assert.deepEqual(call("set_baseline", {
    eligible_is_true: true, score: num(99),
  }), { ok: false });
  assert.throws(() => dispatchGoldenRegression({
    space_id: "global_legacy", method: "status",
    params: { space_id: "other" },
  }));
});

test("status/run/set_baseline: freshness + model binding fail closed", () => {
  const base = {
    must_pass: [true], baseline_kind: "dict", baseline_present: true,
    baseline_score: num(0.9), last_kind: "dict",
    last_score_is_none: false, last_score: num(0.95),
    tolerance: num(0.02), last_blocked: false,
    per_case: [{ must_pass: true, passed_true: true }],
    reasons_kind: "list", reason_is_no_baseline: [],
    last_run_age_seconds: num(3600), max_age_seconds: num(7 * 86400),
    baseline_model_present: true, last_model_present: true,
    models_match: true, expected_model_present: false,
    expected_matches: false,
  };
  assert.equal(call("status", base).blocked, false);
  const stale = call("status",
    { ...base, last_run_age_seconds: num(8 * 86400) });
  assert.equal(stale.blocked, true);
  assert.equal(stale.integrity_code, "stale_last_run");
  assert.equal(call("status",
    { ...base, last_run_age_seconds: { kind: "other" } })
    .integrity_code, "last_run_time_invalid");
  assert.equal(call("status", { ...base, models_match: false })
    .integrity_code, "model_mismatch");
  assert.equal(call("status", {
    ...base, expected_model_present: true, expected_matches: false,
  }).integrity_code, "model_mismatch");
  const rows = [{ value: num(1), weight: num(1), threshold: num(1),
                  must_pass: true }];
  const run = call("run", {
    state: "ok", rows, baseline_kind: "dict", baseline_present: true,
    baseline_score: num(0.9), tolerance: num(0.02),
    failure_index: null, missing_indices: [],
    baseline_model_present: true, last_model_present: true,
    models_match: false,
  });
  assert.deepEqual(run.reason_codes, ["model_mismatch"]);
  assert.equal(run.blocked, true);
  assert.equal(run.eligible, false);
  assert.deepEqual(call("set_baseline", {
    eligible_is_true: true, score: num(0.9),
    last_run_age_seconds: num(30 * 86400),
    max_age_seconds: num(7 * 86400),
  }), { ok: false });
});
