// Kernels transition judgement core tests (dual278 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  KernelsTransitionCoreError,
  dispatchKernelsTransition,
} from "./kernels-transition-judgement.ts";

function transition(params: Record<string, unknown>) {
  return dispatchKernelsTransition({
    space_id: "global_legacy",
    method: "transition",
    params,
  }) as Record<string, unknown>;
}

test("pause verdicts", () => {
  assert.deepEqual(
    transition({ action: "pause", in_legal_set: true }),
    { outcome: "allow", target_state: "paused" });
  assert.deepEqual(
    transition({ action: "pause", in_legal_set: false }),
    { outcome: "refuse" });
});

test("resume verdicts", () => {
  assert.deepEqual(
    transition({ action: "resume", is_paused: true }),
    { outcome: "allow", target_state: "ready" });
  assert.deepEqual(
    transition({ action: "resume", is_paused: false }),
    { outcome: "refuse" });
});

test("bad facts and space claim refused", () => {
  assert.throws(
    () => transition({ action: "pause", in_legal_set: "yes" }),
    KernelsTransitionCoreError);
  assert.throws(
    () => transition({ action: "resume" }),
    KernelsTransitionCoreError);
  assert.throws(
    () => transition({ action: "explode", in_legal_set: true }),
    KernelsTransitionCoreError);
  assert.throws(
    () => transition({ action: "pause", in_legal_set: true,
      space_id: "other" }),
    KernelsTransitionCoreError);
  assert.throws(
    () => dispatchKernelsTransition({
      space_id: "global_legacy", method: "drive", params: {} }),
    KernelsTransitionCoreError);
});
