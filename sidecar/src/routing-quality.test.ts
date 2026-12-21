import assert from "node:assert/strict";
import test from "node:test";

import {
  RoutingQualityCoreError,
  dispatchRoutingQuality,
} from "./routing-quality.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchRoutingQuality({
    space_id: "global_legacy",
    method,
    params,
  }) as any;
const intFact = (text: string) => ({ error: null, text });
const floatFact = (value: number) => ({
  error: null,
  kind: "finite",
  value,
  neg_zero: Object.is(value, -0),
});
const row = (s: string, t: string, e: string) => ({
  kind: "dict",
  successes: intFact(s),
  trials: intFact(t),
  escalated: intFact(e),
});
const emptyRow = () => row("0", "0", "0");

test("record: light success increments trials+successes, savings rounded", () => {
  const v = call("record", {
    grade_is_light: true,
    success: true,
    escalated: false,
    light: row("2", "3", "1"),
    hard: emptyRow(),
    savings_present: true,
    savings: floatFact(0.0012345678),
    state_savings: floatFact(0.01),
    savings_known: intFact("4"),
  });
  assert.equal(v.error, null);
  assert.equal(v.bucket, "light");
  assert.equal(v.trials_text, "4");
  assert.equal(v.successes_text, "3");
  assert.equal(v.escalated_text, null);
  assert.deepEqual(v.estimated_savings, {
    kind: "finite",
    value: 0.011235,
    neg_zero: false,
  });
  assert.equal(v.savings_known_text, "5");
});

test("record: non-light grade is hard bucket; escalated is not a success", () => {
  const v = call("record", {
    grade_is_light: false,
    success: true,
    escalated: true,
    light: emptyRow(),
    hard: row("1", "1", "0"),
    savings_present: false,
    savings: floatFact(0),
    state_savings: floatFact(0),
    savings_known: intFact("0"),
  });
  assert.equal(v.bucket, "hard");
  assert.equal(v.trials_text, "2");
  assert.equal(v.successes_text, null);
  assert.equal(v.escalated_text, "1");
  assert.equal(v.estimated_savings, null);
  assert.equal(v.savings_known_text, null);
});

test("record: conversion errors surface in old touch order", () => {
  const bad = { error: "ValueError", text: null };
  const v = call("record", {
    grade_is_light: true,
    success: true,
    escalated: false,
    light: { kind: "dict", successes: bad, trials: intFact("1"), escalated: intFact("0") },
    hard: emptyRow(),
    savings_present: true,
    savings: { error: "TypeError", kind: "finite", value: null, neg_zero: false },
    state_savings: floatFact(0),
    savings_known: intFact("0"),
  });
  assert.equal(v.error, "ValueError");
  const other = call("record", {
    grade_is_light: true,
    success: false,
    escalated: false,
    light: { kind: "other" },
    hard: emptyRow(),
    savings_present: false,
    savings: floatFact(0),
    state_savings: floatFact(0),
    savings_known: intFact("0"),
  });
  assert.equal(other.error, "AttributeError");
});

test("status: regressed light rate stops downgrade; unknown savings is null", () => {
  const v = call("status", {
    light: row("0", "30", "30"),
    hard_dict_error: null,
    estimated_savings: floatFact(0),
    savings_known: intFact("0"),
    updated_at: floatFact(123.5),
  });
  assert.equal(v.error, null);
  assert.equal(v.judgement.verdict, "regressed");
  assert.equal(v.judgement.successes_text, "0");
  assert.equal(v.judgement.trials_text, "30");
  assert.equal(v.quality_baseline, 0.8);
  assert.equal(v.light_allowed, false);
  assert.equal(v.estimated_savings_usd, null);
  assert.equal(v.savings_known_text, "0");
  assert.deepEqual(v.updated_at, { kind: "finite", value: 123.5, neg_zero: false });
});

test("status: insufficient does not block; known savings reported", () => {
  const v = call("status", {
    light: row("0", "3", "0"),
    hard_dict_error: null,
    estimated_savings: floatFact(0.04),
    savings_known: intFact("40"),
    updated_at: floatFact(0),
  });
  assert.equal(v.judgement.verdict, "insufficient");
  assert.equal(v.light_allowed, true);
  assert.deepEqual(v.estimated_savings_usd, {
    kind: "finite",
    value: 0.04,
    neg_zero: false,
  });
});

test("status: invalid counts refuse like judge_rate", () => {
  const v = call("status", {
    light: row("5", "3", "0"),
    hard_dict_error: null,
    estimated_savings: floatFact(0),
    savings_known: intFact("0"),
    updated_at: floatFact(0),
  });
  assert.equal(v.error, "ValueError");
  assert.match(v.error_message, /successes must be <= trials/);
});

test("space claim mismatch refused", () => {
  assert.throws(
    () =>
      dispatchRoutingQuality({
        space_id: "global_legacy",
        method: "status",
        params: { space_id: "other-space" },
      }),
    RoutingQualityCoreError,
  );
});
