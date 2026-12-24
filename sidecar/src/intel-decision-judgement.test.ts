import assert from "node:assert/strict";
import test from "node:test";

import {
  IntelDecisionCoreError,
  dispatchIntelDecision,
} from "./intel-decision-judgement.ts";

function call(
  method: string,
  params: Record<string, unknown> = {},
) {
  return dispatchIntelDecision({
    space_id: "s1",
    method,
    params,
  });
}

test("space and stop verdicts", () => {
  assert.deepEqual(
    call("risk_signals", { phase: "space", space_kind: "blank" }),
    { action: "refuse_space" });
  assert.deepEqual(
    call("risk_signals", { phase: "space", space_kind: "ok" }),
    { action: "continue" });
  assert.deepEqual(
    call("risk_signals", {
      phase: "body", method_kind: "risk",
      stop: "error", error_source: "get_probe",
    }),
    { action: "raise", source: "get_probe" });
  assert.deepEqual(
    call("score_options", {
      phase: "body", method_kind: "score",
      stop: "refuse_weights",
    }),
    { action: "refuse_weights" });
});

test("forecast verdict", () => {
  assert.deepEqual(
    call("forecast_decision_gate", {
      phase: "body", method_kind: "forecast", stop: null,
      sample_count_capped: 3, sensitive: true,
      forecast_is_dict: false, confidence_state: "none",
      basis_truthy: false,
    }),
    {
      action: "forecast",
      decision_ready: false,
      reasons: ["insufficient_samples", "forecast_missing"],
      confidence: null,
      approval_required: true,
      sensitive_action: true,
      executed: false,
    });
  const ready = call("forecast_decision_gate", {
    phase: "body", method_kind: "forecast", stop: null,
    sample_count_capped: 20, sensitive: false,
    forecast_is_dict: true, confidence_state: "value",
    confidence: 0.8, basis_truthy: true,
  });
  assert.equal(ready.decision_ready, true);
  assert.deepEqual(ready.reasons, []);
});

test("score verdict", () => {
  const verdict = call("score_options", {
    phase: "body", method_kind: "score", stop: null,
    weight_values: [2, 1],
    score_matrix: [[9, 6], [6, 9]],
    id_codepoints: [[97], [98]],
    dropped: 1,
  });
  assert.equal(verdict.action, "score");
  assert.deepEqual(verdict.order, [0, 1]);
  assert.deepEqual(verdict.scores, [8, 7]);
  assert.equal(verdict.recommendation_index, 0);
  assert.equal(verdict.dropped_cross_space, 1);
});

test("risk and opportunity verdicts", () => {
  assert.deepEqual(
    call("risk_signals", {
      phase: "body", method_kind: "risk", stop: null,
      values: [3, 1], thresholds: [10, 2],
      direction_above: [false, true],
      samples_capped: [2, 50], dropped: 0,
    }),
    {
      action: "risk",
      breached: [true, false],
      levels: ["alert", "ok"],
      probability: null,
      probability_notes: [
        "insufficient_samples",
        "rule_signal_only_no_model",
      ],
      alert_indices: [0],
      dropped_cross_space: 0,
      auto_action_taken: false,
      approval_required_for_action: true,
    });
  const cards = call("opportunity_cards", {
    phase: "body", method_kind: "opportunity", stop: null,
    outcomes: ["kept", "rejected", "kept"],
    age_days: [1, 83], relevance: [2, 0], dropped: 1,
  });
  assert.deepEqual(cards.order, [0, 1]);
  assert.deepEqual(cards.stale, [false, true]);
  assert.equal(cards.rejected, 1);
  assert.equal(cards.contacted_anyone, false);
});

test("space guard and unknown phase/method refuse", () => {
  assert.throws(
    () => dispatchIntelDecision({
      space_id: "s1",
      method: "risk_signals",
      params: { phase: "space", space_kind: "ok", space_id: "other" },
    }),
    IntelDecisionCoreError,
  );
  assert.throws(
    () => call("risk_signals", { phase: "nope" }),
    IntelDecisionCoreError,
  );
  assert.throws(
    () => dispatchIntelDecision({
      space_id: "s1", method: "nope", params: {},
    }),
    IntelDecisionCoreError,
  );
});
