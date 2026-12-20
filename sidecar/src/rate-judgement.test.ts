import assert from "node:assert/strict";
import test from "node:test";

import {
  RateJudgementCoreError,
  dispatchRateJudgement,
} from "./rate-judgement.ts";

function int(v: number) {
  return { t: "int", v };
}
function num(v: number) {
  return { t: "number", v };
}

function judge(
  successes: unknown,
  trials: unknown,
  baseline: unknown = num(0.5),
  space = "global_legacy",
) {
  return dispatchRateJudgement({
    space_id: space,
    method: "judge",
    params: { successes, trials, baseline },
  }) as Record<string, unknown>;
}

test("small samples are insufficient, never dressed as improvement", () => {
  const out = judge(int(2), int(3));
  assert.equal(out.verdict, "insufficient");
  assert.equal(out.rate, 2 / 3);
  assert.equal(out.posterior_mean, 0.6);
  assert.ok(Math.abs((out.ci_low as number) - 0.1941) < 1e-9);
  assert.ok(Math.abs((out.ci_high as number) - 0.9324) < 1e-9);
  assert.ok(
    Math.abs((out.prob_above_baseline as number) - 0.687462507967812) < 1e-9,
  );
  const empty = judge(int(0), int(0));
  assert.equal(empty.rate, null);
  assert.equal(empty.posterior_mean, 0.5);
  assert.equal(empty.verdict, "insufficient");
});

test("credible improvement, regression and inconclusive verdicts", () => {
  assert.equal(judge(int(90), int(100)).verdict, "improved");
  assert.equal(judge(int(10), int(100)).verdict, "regressed");
  const mid = judge(int(50), int(100));
  assert.equal(mid.verdict, "inconclusive");
  assert.ok(Math.abs((mid.ci_low as number) - 0.40365) < 1e-9);
  assert.ok(Math.abs((mid.ci_high as number) - 0.59635) < 1e-9);
  const custom = judge(int(37), int(80), num(0.4));
  assert.equal(custom.baseline, 0.4);
  assert.ok(
    Math.abs((custom.prob_above_baseline as number) - 0.8757932993541769) <
      1e-9,
  );
});

test("baseline edges 0 and 1 judge exactly", () => {
  assert.equal(judge(int(5), int(10), int(0)).verdict, "improved");
  assert.equal(judge(int(5), int(10), int(0)).prob_above_baseline, 1);
  assert.equal(judge(int(5), int(10), int(1)).verdict, "regressed");
  assert.equal(judge(int(5), int(10), int(1)).prob_above_baseline, 0);
});

test("invalid counts and baseline refuse with the exact texts", () => {
  const cases: Array<[unknown, unknown, unknown, string]> = [
    [int(-1), int(10), num(0.5), "successes must be >= 0"],
    [int(11), int(10), num(0.5), "successes must be <= trials"],
    [{ t: "bool" }, int(10), num(0.5), "successes must be int, got bool"],
    [num(3), int(10), num(0.5), "successes must be int, got float"],
    [
      { t: "other", type: "str" },
      int(10),
      num(0.5),
      "successes must be int, got str",
    ],
    [int(5), int(10), { t: "bool" }, "baseline must be a number"],
    [int(5), int(10), { t: "other", type: "str" }, "baseline must be a number"],
    [int(5), int(10), { t: "nonfinite" }, "baseline must be within [0, 1]"],
    [int(5), int(10), num(1.5), "baseline must be within [0, 1]"],
    [int(5), int(10), num(-0.1), "baseline must be within [0, 1]"],
  ];
  for (const [s, n, b, message] of cases) {
    assert.throws(
      () => judge(s, n, b),
      (error: unknown) =>
        error instanceof RateJudgementCoreError &&
        error.reason === "rate_invalid" &&
        error.message === message,
    );
  }
});

test("huge counts refuse as overflow, never a fabricated verdict", () => {
  const huge = { t: "bigint", text: `1${"0".repeat(400)}` };
  assert.throws(
    () => judge(huge, huge),
    (error: unknown) =>
      error instanceof RateJudgementCoreError &&
      error.reason === "rate_overflow",
  );
  assert.throws(
    () => judge(int(5), int(10), huge),
    (error: unknown) =>
      error instanceof RateJudgementCoreError &&
      error.reason === "rate_overflow",
  );
});

test("space guard refuses missing and cross-space claims", () => {
  assert.throws(
    () =>
      dispatchRateJudgement({
        space_id: "",
        method: "judge",
        params: { successes: int(1), trials: int(10), baseline: num(0.5) },
      }),
    (error: unknown) =>
      error instanceof RateJudgementCoreError &&
      error.reason === "space_missing",
  );
  assert.throws(
    () =>
      dispatchRateJudgement({
        space_id: "global_legacy",
        method: "judge",
        params: {
          successes: int(1),
          trials: int(10),
          baseline: num(0.5),
          space_id: "other-space",
        },
      }),
    (error: unknown) =>
      error instanceof RateJudgementCoreError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchRateJudgement({
        space_id: "global_legacy",
        method: "judge",
        params: {
          successes: int(1),
          trials: int(10),
          baseline: num(0.5),
          rate_space_id: "other-space",
        },
      }),
    (error: unknown) =>
      error instanceof RateJudgementCoreError &&
      error.reason === "space_mismatch",
  );
});

test("unknown method refuses", () => {
  assert.throws(
    () =>
      dispatchRateJudgement({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    (error: unknown) =>
      error instanceof RateJudgementCoreError &&
      error.reason === "unknown_method",
  );
});
