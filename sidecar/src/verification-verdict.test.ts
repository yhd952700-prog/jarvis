import assert from "node:assert/strict";
import test from "node:test";

import {
  VerificationVerdictCoreError,
  dispatchVerificationVerdict,
} from "./verification-verdict.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchVerificationVerdict({
    space_id: "global_legacy",
    method,
    params,
  }) as any;
const precheck = (params: Record<string, unknown>) =>
  call("precheck", params);
const facts = (over: Record<string, unknown> = {}) => ({
  is_dict: true,
  has_success: false,
  success_truthy: false,
  has_failed: false,
  failed_truthy: false,
  has_criteria: false,
  ...over,
});
const scoreFact = (value: number) => ({
  error: null,
  kind: "finite",
  value,
  neg_zero: Object.is(value, -0),
});

test("no criteria: success flag decides verified/failed/unknown", () => {
  const ok = precheck(facts({ has_success: true, success_truthy: true }));
  assert.equal(ok.action, "verdict");
  assert.equal(ok.flag, true);
  assert.equal(ok.verdict, "verified");
  assert.deepEqual(ok.score, { kind: "finite", value: 1, neg_zero: false });
  assert.equal(ok.reason_kind, "no_criteria_success");

  const bad = precheck(facts({ has_success: true, success_truthy: false }));
  assert.equal(bad.verdict, "failed");
  assert.equal(bad.reason_kind, "no_criteria_failed");

  const amb = precheck(facts());
  assert.equal(amb.flag, null);
  assert.equal(amb.verdict, "unknown");
  assert.equal(amb.reason_kind, "no_criteria_ambiguous");

  // failed key is the inverse signal; success key wins when both present.
  assert.equal(
    precheck(facts({ has_failed: true, failed_truthy: true })).verdict,
    "failed",
  );
  assert.equal(
    precheck(facts({ has_failed: true, failed_truthy: false })).verdict,
    "verified",
  );
  assert.equal(
    precheck(
      facts({
        has_success: true,
        success_truthy: true,
        has_failed: true,
        failed_truthy: true,
      }),
    ).verdict,
    "verified",
  );
  // Non-dict result has no flag at all.
  assert.equal(precheck(facts({ is_dict: false })).verdict, "unknown");
});

test("criteria: explicit failure short-circuits, else match", () => {
  const failed = precheck(
    facts({ has_criteria: true, has_success: true, success_truthy: false }),
  );
  assert.equal(failed.action, "verdict");
  assert.equal(failed.verdict, "failed");
  assert.equal(failed.reason_kind, "criteria_failed");

  for (const over of [
    { has_success: true, success_truthy: true },
    {},
    { is_dict: false },
  ]) {
    const m = precheck(facts({ has_criteria: true, ...over }));
    assert.equal(m.action, "match");
    assert.equal(m.verdict, null);
  }
});

test("verdict thresholds: >=1 verified, >=0.7 partial, else failed", () => {
  const v = (value: number, count = 10) =>
    call("verdict", { score: scoreFact(value), criteria_count: count });
  assert.equal(v(1).verdict, "verified");
  assert.equal(v(1.5).verdict, "verified");
  assert.equal(v(0.999).verdict, "partial");
  assert.equal(v(0.7).verdict, "partial");
  assert.equal(v(0.6999).verdict, "failed");
  assert.equal(v(0).verdict, "failed");
  assert.equal(v(-0.5).verdict, "failed");
  assert.equal(v(0.8).matched_count, "8");
  assert.equal(v(0.8).reason_kind, "criteria_matched");
  assert.equal(v(0.8).error, null);
});

test("matched count is Python round-half-even on the double product", () => {
  const v = (value: number, count: number) =>
    call("verdict", { score: scoreFact(value), criteria_count: count });
  assert.equal(v(0.25, 10).matched_count, "2"); // 2.5 -> 2
  assert.equal(v(0.35, 10).matched_count, "4"); // 3.5 -> 4 (double > 3.5)
  assert.equal(v(0.5, 5).matched_count, "2"); // 2.5 -> 2
  assert.equal(v(0.5, 7).matched_count, "4"); // 3.5 -> 4
  assert.equal(v(-0.25, 10).matched_count, "-2");
});

test("score conversion and round errors surface as error facts", () => {
  const conv = call("verdict", {
    score: { error: "TypeError", kind: "finite", value: null, neg_zero: false },
    criteria_count: 3,
  });
  assert.equal(conv.error, "TypeError");
  assert.equal(conv.verdict, null);

  const nan = call("verdict", {
    score: { error: null, kind: "nan", value: null, neg_zero: false },
    criteria_count: 3,
  });
  assert.equal(nan.error, "ValueError"); // round(nan) in Python
  assert.equal(nan.verdict, "failed"); // nan >= thresholds is false

  const inf = call("verdict", {
    score: { error: null, kind: "inf", value: null, neg_zero: false },
    criteria_count: 3,
  });
  assert.equal(inf.error, "OverflowError"); // round(inf) in Python
  assert.equal(inf.verdict, "verified");
});

test("space claim mismatch and unknown method refused", () => {
  assert.throws(
    () =>
      dispatchVerificationVerdict({
        space_id: "global_legacy",
        method: "precheck",
        params: { space_id: "other", ...facts() },
      }),
    VerificationVerdictCoreError,
  );
  assert.throws(() => call("nope", {}), VerificationVerdictCoreError);
});
