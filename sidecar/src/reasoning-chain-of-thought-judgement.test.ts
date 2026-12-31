// Chain-of-thought reasoning judgement core
// tests (dual290 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  ReasoningChainOfThoughtCoreError,
  dispatchReasoningChainOfThought,
} from "./reasoning-chain-of-thought-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchReasoningChainOfThought({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

function reason(method: string, params: Record<string, unknown>) {
  try {
    judge(method, params);
  } catch (error) {
    assert.ok(error instanceof ReasoningChainOfThoughtCoreError);
    return (error as ReasoningChainOfThoughtCoreError).reason;
  }
  throw new Error("expected refusal");
}

const okProbe = { outcome: "value", truthy: true };
const noProbe = { outcome: "value", truthy: false };

test("create_step clamp incl NaN quirk and picks", () => {
  const verdict = judge("create_step", {
    list_outcome: "value",
    confidence: { t: "float", v: 1.7 },
    strategy_probe: noProbe,
    metadata_probe: okProbe,
  });
  assert.equal(verdict.pick, "create");
  assert.equal(verdict.confidence, 1.0);
  assert.equal(verdict.strategy_pick, "engine");
  assert.equal(verdict.metadata_pick, "given");
  const nan = judge("create_step", {
    list_outcome: "value",
    confidence: { t: "nan" },
    strategy_probe: okProbe,
    metadata_probe: noProbe,
  });
  assert.equal(nan.confidence, 1.0);
  const refused = judge("create_step", {
    list_outcome: "value",
    confidence: { t: "other", type_name: "str" },
    strategy_probe: { outcome: "error" },
    metadata_probe: { outcome: "error" },
  });
  assert.equal(refused.pick, "raise_confidence");
});

test("validate_premises first unknown and probe error", () => {
  assert.deepEqual(
    judge("validate_premises", {
      membership: [true, false],
      probe_error: false,
    }),
    { pick: "raise_at", index: 1 },
  );
  assert.deepEqual(
    judge("validate_premises", {
      membership: [true],
      probe_error: true,
    }),
    { pick: "raise_probe" },
  );
  assert.equal(
    reason("validate_premises", {
      membership: [false, true],
      probe_error: false,
    }),
    "bad_facts",
  );
});

test("finalize premises default excludes corrections", () => {
  assert.deepEqual(
    judge("finalize_premises", {
      premises_is_none: true,
      is_correction: [false, true, false],
    }),
    { pick: "default", indices: [0, 2] },
  );
});

function pairFacts(severityKind: string) {
  const negation = Array.from({ length: 9 }, () => ({
    pos_a: false,
    neg_b: false,
    neg_a: false,
    pos_b: false,
    overlap_ab: null,
    overlap_ba: null,
  }));
  const quantifier = Array.from({ length: 5 }, () => ({
    q1_a: false,
    q2_b: false,
    q2_a: false,
    q1_b: false,
  }));
  if (severityKind === "negation") {
    negation[0] = {
      pos_a: true,
      neg_b: true,
      neg_a: false,
      pos_b: false,
      overlap_ab: true,
      overlap_ba: null,
    };
  }
  if (severityKind === "quantifier") {
    quantifier[0] = {
      q1_a: true,
      q2_b: true,
      q2_a: false,
      q1_b: false,
    };
  }
  return { a: 0, b: 1, negation, quantifier };
}

test("detect contradictions severity picks", () => {
  const verdict = judge("detect_contradictions", {
    probe_error: false,
    contents_count: 2,
    pairs: [pairFacts("negation")],
  });
  assert.deepEqual(verdict.contradictions, [
    { a: 0, b: 1, severity: 0.8 },
  ]);
  const quant = judge("detect_contradictions", {
    probe_error: false,
    contents_count: 2,
    pairs: [pairFacts("quantifier")],
  });
  assert.deepEqual(quant.contradictions, [
    { a: 0, b: 1, severity: 0.5 },
  ]);
  const none = judge("detect_contradictions", {
    probe_error: false,
    contents_count: 2,
    pairs: [pairFacts("none")],
  });
  assert.deepEqual(none.contradictions, []);
});

test("auto confidence weighted average and overall discount", () => {
  const verdict = judge("auto_confidence", {
    steps: [
      {
        type_tag: "premise",
        type_probe_error: false,
        confidence: { t: "float", v: 0.6 },
      },
      {
        type_tag: "correction",
        type_probe_error: false,
        confidence: { t: "float", v: 0.8 },
      },
    ],
  });
  assert.deepEqual(verdict.value, {
    t: "float",
    v: (0.6 + 0.8 * 0.5) / 1.5,
  });
  const overall = judge("finalize_overall", {
    confidence_present: true,
    confidence: { t: "float", v: 0.9 },
    auto: null,
    severities: [0.5, 0.8],
  });
  assert.deepEqual(overall.value, { t: "float", v: 0.54 });
  const nanOverall = judge("finalize_overall", {
    confidence_present: false,
    confidence: null,
    auto: { t: "nan" },
    severities: [0.8],
  });
  assert.deepEqual(nanOverall.value, { t: "float", v: 0.0 });
});

test("space guard and unknown method refused", () => {
  assert.equal(
    reason("create_step", { space_id: "other-space" }),
    "space_mismatch",
  );
  assert.equal(reason("nope", {}), "unknown_method");
  assert.equal(
    reason("steps_by_type", { matches: [1] }),
    "bad_facts",
  );
});
