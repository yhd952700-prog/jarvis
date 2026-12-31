import assert from "node:assert/strict";
import test from "node:test";

import {
  IntelRecommendIntentCoreError,
  dispatchIntelRecommendIntent,
} from "./intel-recommend-intent-judgement.ts";

function call(
  method: string,
  params: Record<string, unknown> = {},
) {
  return dispatchIntelRecommendIntent({
    space_id: "s1",
    method,
    params,
  });
}

test("space and stop verdicts", () => {
  assert.deepEqual(
    call("intent_gate", { phase: "space", space_kind: "blank" }),
    { action: "refuse_space" });
  assert.deepEqual(
    call("intent_gate", { phase: "space", space_kind: "ok" }),
    { action: "continue" });
  assert.deepEqual(
    call("rule_recommend", {
      phase: "body", method_kind: "recommend",
      stop: "error", error_source: "get_probe",
    }),
    { action: "raise", source: "get_probe" });
  assert.deepEqual(
    call("emotion_triage", {
      phase: "body", method_kind: "emotion",
      stop: "refuse_owner",
    }),
    { action: "refuse_owner" });
});

test("recommend ranking and reasons", () => {
  const out = call("rule_recommend", {
    phase: "body", method_kind: "recommend", stop: null,
    dropped: 1,
    rows: [
      { id_codepoints: [98], score: 2, tag_values: [2, -1] },
      { id_codepoints: [97], score: 2, tag_values: [0] },
    ],
  });
  assert.deepEqual(out.recommendations, [
    { row: 1, score: 2, reason_tags: [] },
    { row: 0, score: 2, reason_tags: [0] },
  ]);
  assert.equal(out.model_used, false);
  assert.equal(out.mode, "rule_cold_start");
  assert.equal(out.dropped_cross_space, 1);
});

test("intent keyword order and high risk", () => {
  const points = (text: string) =>
    [...text].map((ch) => ch.codePointAt(0));
  const pay = call("intent_gate", {
    phase: "body", method_kind: "intent", stop: null,
    lowered_codepoints: points("please pay and send"),
  });
  assert.equal(pay.intent, "payment");
  assert.equal(pay.high_risk, true);
  assert.equal(pay.approval_required, true);
  assert.equal(pay.permission_granted, false);
  const read = call("intent_gate", {
    phase: "body", method_kind: "intent", stop: null,
    lowered_codepoints: points("show the list"),
  });
  assert.equal(read.intent, "read");
  const unknown = call("intent_gate", {
    phase: "body", method_kind: "intent", stop: null,
    lowered_codepoints: points("hello"),
  });
  assert.equal(unknown.intent, "unknown");
  // Intent-check: whole words, shadow folds, negation.
  const gate = (text: string) => call("intent_gate", {
    phase: "body", method_kind: "intent", stop: null,
    lowered_codepoints: points(text),
  }).intent;
  assert.equal(gate("show the payload"), "read");
  assert.equal(gate("list the sender"), "read");
  assert.equal(gate("post tomorrow, show calendar"), "read");
  assert.equal(gate("do not pay"), "unknown");
  assert.equal(gate("不要付款"), "unknown");
  assert.equal(gate("p4y him"), "payment");
  assert.equal(gate("付 款"), "payment");
  assert.equal(gate("s3nd it"), "send");
  assert.equal(gate("publ1sh it"), "publish");
  assert.equal(gate("transfer  money"), "payment");
  assert.equal(gate("do not pay, send it instead"), "send");
  assert.equal(gate("make an account"), "create");
});

test("emotion bands and queue order", () => {
  const out = call("emotion_triage", {
    phase: "body", method_kind: "emotion", stop: null,
    dropped: 0, scores: [0.5, -0.6, -0.1, 0],
  });
  assert.deepEqual(out.queue, [
    { row: 1, sentiment_score: -0.6, priority: "human_first" },
    { row: 2, sentiment_score: -0.1, priority: "watch" },
    { row: 3, sentiment_score: 0, priority: "normal" },
    { row: 0, sentiment_score: 0.5, priority: "normal" },
  ]);
  assert.equal(out.auto_replied, false);
});

test("manifest membership and completeness", () => {
  const points = (text: string) =>
    [...text].map((ch) => ch.codePointAt(0));
  const out = call("multimodal_manifest", {
    phase: "body", method_kind: "manifest", stop: null,
    dropped: 0,
    rows: [
      {
        modality_kind: "str",
        modality_codepoints: points("text"),
        modality_member: true,
        status_kind: "str",
        status_codepoints: points("available"),
        status_member: true,
        status_available: true,
      },
      {
        modality_kind: "str",
        modality_codepoints: points("smell"),
        modality_member: false,
        status_kind: "str",
        status_codepoints: points("unavailable"),
        status_member: true,
        status_available: false,
      },
    ],
  });
  assert.deepEqual(out.rows, [
    { modality_known: true, status_known: true, understood: true },
    { modality_known: false, status_known: true, understood: false },
  ]);
  assert.equal(out.complete, false);
  assert.equal(out.fabricated, false);
  assert.throws(
    () => call("nope", { phase: "body" }),
    IntelRecommendIntentCoreError);
});
