import assert from "node:assert/strict";
import test from "node:test";

import { dispatchRadarAssessment } from "./radar-assessment.ts";

function call(method: string, params: Record<string, unknown>, space = "space-a") {
  return dispatchRadarAssessment({ space_id: space, method, params });
}

const seriesBase = {
  sample_count: 5, kind_code: 0, favourable_code: 0,
  trend_code: 0, confidence: 0.9, latest_outlier: false,
};

test("series favourable trend is opportunity with approval", () => {
  assert.deepEqual(call("series", seriesBase), {
    verdict_code: 0, plan_code: 0, requires_approval: true,
  });
});

test("series adverse inventory vs price plan codes", () => {
  assert.deepEqual(
    call("series", { ...seriesBase, trend_code: 1, kind_code: 1 }),
    { verdict_code: 1, plan_code: 1, requires_approval: true });
  assert.deepEqual(
    call("series", { ...seriesBase, trend_code: 1, kind_code: 0 }),
    { verdict_code: 1, plan_code: 2, requires_approval: true });
});

test("series gate: low confidence without outlier is none, outlier watches", () => {
  assert.deepEqual(
    call("series", { ...seriesBase, confidence: 0.1 }),
    { verdict_code: -1, plan_code: -1, requires_approval: false });
  assert.deepEqual(
    call("series", {
      ...seriesBase, confidence: 0.1, trend_code: 2, latest_outlier: true,
    }),
    { verdict_code: 2, plan_code: 3, requires_approval: false });
});

test("series under 3 samples and unknown codes yield no direction", () => {
  assert.deepEqual(
    call("series", { ...seriesBase, sample_count: 2, latest_outlier: true }),
    { verdict_code: -1, plan_code: -1, requires_approval: false });
  assert.deepEqual(
    call("series", { ...seriesBase, favourable_code: 2 }),
    { verdict_code: -1, plan_code: -1, requires_approval: false });
});

test("schedule overlap pairs in start order, touching is no conflict", () => {
  const out = call("schedule", {
    intervals: [
      { index: 0, start_ts: 10, end_ts: 12 },
      { index: 1, start_ts: 0, end_ts: 5 },
      { index: 2, start_ts: 5, end_ts: 9 },
      { index: 3, start_ts: 4, end_ts: 6 },
    ],
  });
  assert.deepEqual(out, { pairs: [[1, 3], [3, 2]] });
});

test("file verdict precedence disappeared > changed > event", () => {
  assert.deepEqual(call("file", {
    baseline_present: true, current_present: false,
    fingerprint_equal: false, hinted: true,
  }), { verdict_code: 1, plan_code: 0, requires_approval: false });
  assert.deepEqual(call("file", {
    baseline_present: true, current_present: true,
    fingerprint_equal: false, hinted: true,
  }), { verdict_code: 2, plan_code: 1, requires_approval: true });
  assert.deepEqual(call("file", {
    baseline_present: false, current_present: true,
    fingerprint_equal: false, hinted: true,
  }), { verdict_code: 2, plan_code: 2, requires_approval: false });
  assert.deepEqual(call("file", {
    baseline_present: true, current_present: true,
    fingerprint_equal: true, hinted: false,
  }), { verdict_code: -1, plan_code: -1, requires_approval: false });
});

test("goals converts only overdue and stalled", () => {
  assert.deepEqual(call("goals", {
    entries: [
      { index: 0, verdict_code: 0 }, { index: 1, verdict_code: 2 },
      { index: 2, verdict_code: 1 },
    ],
  }, "global_legacy"), {
    converted: [
      { index: 0, verdict_code: 0 }, { index: 2, verdict_code: 1 },
    ],
  });
});

test("space mismatch and invalid facts fail closed", () => {
  assert.throws(
    () => call("series", { ...seriesBase, space_id: "space-b" }),
    /does not match/);
  assert.throws(
    () => call("series", { ...seriesBase, confidence: "high" }),
    /finite number/);
  assert.throws(() => call("nope", {}), /unknown radar assessment/);
  assert.throws(
    () => dispatchRadarAssessment(
      { space_id: "", method: "series", params: seriesBase }),
    /space_id is required/);
});
