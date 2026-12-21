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
    baseline_score: num(0.9),
    last_kind: "dict",
    last_score_is_none: false,
    reasons_kind: "list",
    reason_is_no_baseline: [true],
  };
  assert.deepEqual(call("status", base), {
    cases: 3, must_pass_cases: 2, baseline_score: { kind: "number", value: 0.9 },
    blocked: false, reasons_source: "last",
  });
  assert.deepEqual(call("status", {
    ...base, baseline_score: { kind: "other" },
    reason_is_no_baseline: [],
  }).blocked, true);
  assert.deepEqual(call("status", {
    ...base, baseline_score: { kind: "bool", value: true },
  }).baseline_score, { kind: "number", value: 1 });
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
    eligible_truthy: true, score: num(0.5),
  }), { ok: true });
  assert.throws(() => dispatchGoldenRegression({
    space_id: "global_legacy", method: "status",
    params: { space_id: "other" },
  }));
});
