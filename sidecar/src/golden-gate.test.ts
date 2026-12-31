import assert from "node:assert/strict";
import test from "node:test";

import { GoldenGateCoreError, dispatchGoldenGate } from "./golden-gate.ts";

function verdict(overrides: Record<string, unknown> = {}) {
  return dispatchGoldenGate({
    space_id: "global_legacy",
    method: "normalize",
    params: {
      raw_kind: "data",
      state: "",
      baseline_set: null,
      has_baseline: null,
      baseline_present: false,
      baseline_score_key_present: false,
      baseline_score_nonnull: false,
      blocked: null,
      is_blocked: null,
      allowed: null,
      ok: null,
      passed: null,
      last_is_dict: false,
      last_passed: null,
      last_blocked_truthy: false,
      last_state: "",
      last_score_nonnull: false,
      last_run_at_nonnull: false,
      ...overrides,
    },
  });
}

test("bool verdicts and empty shape fail closed", () => {
  assert.equal(verdict({ raw_kind: "bool_true" }).state, "passed");
  assert.equal(verdict({ raw_kind: "bool_false" }).state, "blocked");
  const empty = verdict({ raw_kind: "empty" });
  assert.equal(empty.allowed, false);
  assert.equal(empty.state, "unknown");
  assert.equal(empty.reason_code, "unknown_shape");
});

test("no baseline allows registered-unverified even when blocked", () => {
  const out = verdict({
    baseline_score_key_present: true,
    baseline_score_nonnull: false,
    blocked: true,
  });
  assert.equal(out.allowed, true);
  assert.equal(out.state, "no_baseline");
  assert.equal(verdict({ state: "no_baseline", blocked: true }).state, "no_baseline");
});

test("blocked judged before allowed=false", () => {
  const out = verdict({ baseline_set: true, blocked: true, allowed: false });
  assert.equal(out.reason_code, "blocked");
  assert.equal(
    verdict({ baseline_set: true, allowed: false }).reason_code,
    "not_allowed",
  );
});

test("last-run blocked state rejects even when passed flag true", () => {
  const out = verdict({
    baseline_set: true,
    blocked: false,
    last_is_dict: true,
    last_passed: true,
    last_state: "blocked",
  });
  assert.equal(out.allowed, false);
  assert.equal(out.reason_code, "last_blocked");
});

test("baseline set without pass evidence fails closed", () => {
  const out = verdict({ baseline_set: true, blocked: false });
  assert.equal(out.allowed, false);
  assert.equal(out.reason_code, "baseline_no_pass");
  const passed = verdict({
    baseline_set: true,
    blocked: false,
    last_score_nonnull: true,
  });
  assert.equal(passed.state, "passed");
});

test("no baseline evidence: passed flag passes, otherwise unknown", () => {
  assert.equal(verdict({ passed: true }).state, "passed");
  assert.equal(verdict({ allowed: true }).reason_code, "gate_passed");
  const unknown = verdict({});
  assert.equal(unknown.allowed, false);
  assert.equal(unknown.state, "unknown");
});

test("payload cross-space claim refused", () => {
  assert.throws(
    () =>
      dispatchGoldenGate({
        space_id: "global_legacy",
        method: "normalize",
        params: { raw_kind: "data", golden_gate_space_id: "other-space" },
      }),
    (error: unknown) =>
      error instanceof GoldenGateCoreError &&
      error.reason === "space_mismatch",
  );
});
