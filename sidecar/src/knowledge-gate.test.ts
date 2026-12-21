import assert from "node:assert/strict";
import test from "node:test";

import {
  KnowledgeGateCoreError,
  dispatchKnowledgeGate,
} from "./knowledge-gate.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchKnowledgeGate({
    space_id: "global_legacy",
    method,
    params,
  }) as any;

const cp = (value: string) => [...value].map((ch) => ch.codePointAt(0));
const text = (value: string) => ({ kind: "str", codepoints: cp(value) });
const num = (value: number) => ({ kind: "float", value, truthy: value !== 0 });
const container = (over: Record<string, unknown> = {}) => ({
  negative_flags: [false, false, false, false],
  has_false: [false, false, false],
  status: text(""),
  reason: text(""),
  ...over,
});
const gate = (over: Record<string, unknown> = {}) =>
  call("gate", {
    min_score_env: null,
    min_margin_env: null,
    retrieval: null,
    containers: [container()],
    hits: [num(0.9), num(0.5)],
    ...over,
  });

test("config: env thresholds parse with python float semantics", () => {
  assert.deepEqual(call("config", { min_score_env: null, min_margin_env: null }), {
    min_score: 0.25,
    min_margin: 0.02,
    zero_threshold: false,
    env_invalid: [false, false],
  });
  const zero = call("config", {
    min_score_env: cp(" 0_0.0 "),
    min_margin_env: cp("garbage"),
  });
  assert.equal(zero.min_score, 0);
  assert.equal(zero.min_margin, 0.02);
  assert.equal(zero.zero_threshold, true);
  const inf = call("config", {
    min_score_env: cp("-inf"),
    min_margin_env: cp("nan"),
  });
  assert.deepEqual(inf.min_score, { special: "-inf" });
  assert.deepEqual(inf.min_margin, { special: "nan" });
  assert.equal(inf.zero_threshold, true);
});

test("gate authoritative: no_relevant reason normalized, ok injects", () => {
  const abstain = gate({
    retrieval: {
      status: text(" No_Relevant "),
      reason: text("EMPTY_CORPUS"),
      top_score: num(0.1),
      runner_up_score: { kind: "none", truthy: false },
    },
    hits: [],
  });
  assert.equal(abstain.outcome, "authoritative_no_relevant");
  assert.equal(abstain.reason, "empty_corpus");
  assert.equal(abstain.gate, "knowledge");

  const unknownReason = gate({
    retrieval: {
      status: text("no_relevant"),
      reason: { kind: "none" },
      top_score: { kind: "none", truthy: false },
      runner_up_score: { kind: "none", truthy: false },
    },
    hits: [],
  });
  assert.equal(unknownReason.reason, "below_threshold");

  const ok = gate({
    retrieval: {
      status: text("ok"),
      reason: text("ambiguous"),
      top_score: num(0.9),
      runner_up_score: num(0.5),
    },
  });
  assert.equal(ok.outcome, "inject");
  assert.equal(ok.reason, null);
  assert.deepEqual(ok.qualified_indices, [0, 1]);

  const inconsistent = gate({
    retrieval: {
      status: text("ok"),
      reason: { kind: "none" },
      top_score: { kind: "none", truthy: false },
      runner_up_score: { kind: "none", truthy: false },
    },
    hits: [],
  });
  assert.equal(inconsistent.outcome, "inconsistent");

  const anomaly = gate({
    retrieval: {
      status: text("ok"),
      reason: { kind: "none" },
      top_score: num(0.9),
      runner_up_score: num(0.5),
    },
    hits: [num(0.9), { kind: "str", codepoints: cp("junk"), truthy: true }],
  });
  assert.equal(anomaly.outcome, "score_anomaly");
});

test("gate legacy: union signals, score gate, qualified filter", () => {
  const legacy = gate({
    containers: [container({ negative_flags: [false, true, false, false] })],
  });
  assert.equal(legacy.outcome, "legacy_no_relevant");
  assert.equal(legacy.gate, "gateway");

  const low = gate({ hits: [num(0.2), num(0.1)] });
  assert.equal(low.outcome, "low_score");
  assert.equal(low.top_score, 0.2);
  assert.equal(low.runner_up_score, 0.1);
  assert.equal(low.min_score, 0.25);

  const ambiguous = gate({ hits: [num(0.9), num(0.89)] });
  assert.equal(ambiguous.outcome, "ambiguous");

  const inject = gate({ hits: [num(0.9), num(0.1), num(0.5)] });
  assert.equal(inject.outcome, "inject");
  assert.deepEqual(inject.qualified_indices, [0, 2]);
  assert.equal(inject.candidates, 3);

  const empty = gate({ hits: [] });
  assert.equal(empty.outcome, "legacy_no_relevant");
});

test("gate: huge int score overflow refused in scan order", () => {
  const huge = { kind: "int", value: "1" + "0".repeat(400), truthy: true };
  assert.throws(
    () => gate({ hits: [huge] }),
    (err: any) =>
      err instanceof KnowledgeGateCoreError && err.reason === "score_overflow",
  );
  // Legacy signal short-circuits before the score gate conversion.
  const legacy = gate({
    containers: [container({ has_false: [true, false, false] })],
    hits: [huge],
  });
  assert.equal(legacy.outcome, "legacy_no_relevant");
});

test("space claim mismatch refused", () => {
  assert.throws(
    () => call("config", { space_id: "other-space" }),
    KnowledgeGateCoreError,
  );
});
