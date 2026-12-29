import assert from "node:assert/strict";
import test from "node:test";

import {
  PkceVerifierCoreError,
  dispatchPkceVerifier,
} from "./pkce-verifier-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchPkceVerifier({
    space_id: "global_legacy",
    method: "pkce_verifier_judgement",
    params,
  });
}

function facts(
  length: number,
  other = 0,
  trailingNewline = false,
): Record<string, unknown> {
  return {
    value_kind: "str",
    length,
    alpha: length - other,
    digit: 0,
    dash: 0,
    dot: 0,
    underscore: 0,
    tilde: 0,
    other,
    trailing_newline: trailingNewline,
    distinct: Math.min(length, 34),
    period: 0,
    predictable: 0,
  };
}

test("43-128 unreserved characters accept", () => {
  assert.deepEqual(call(facts(43)), { action: "accept" });
  assert.deepEqual(call(facts(128)), { action: "accept" });
  assert.deepEqual(
    call({
      value_kind: "str",
      length: 48,
      alpha: 12,
      digit: 12,
      dash: 6,
      dot: 6,
      underscore: 6,
      tilde: 6,
      other: 0,
      trailing_newline: false,
      distinct: 20,
      period: 0,
      predictable: 0,
    }),
    { action: "accept" },
  );
});

test("out-of-shape verifiers reject", () => {
  assert.deepEqual(call(facts(0)), { action: "reject" });
  assert.deepEqual(call(facts(42)), { action: "reject" });
  assert.deepEqual(call(facts(129)), { action: "reject" });
  assert.deepEqual(call(facts(43, 1)), { action: "reject" });
  assert.deepEqual(call({ value_kind: "other" }), {
    action: "reject",
  });
});

test("trailing newline refused (pkce-check-c consistency)", () => {
  assert.deepEqual(call(facts(44, 1, true)), { action: "reject" });
  assert.deepEqual(call(facts(129, 1, true)), { action: "reject" });
  assert.deepEqual(call(facts(43, 1, true)), { action: "reject" });
  assert.deepEqual(call(facts(45, 2, true)), { action: "reject" });
});

test("space guard, bad facts and unknown method refuse", () => {
  assert.throws(
    () =>
      dispatchPkceVerifier({
        space_id: "global_legacy",
        method: "pkce_verifier_judgement",
        params: { ...facts(43), space_id: "space-a" },
      }),
    PkceVerifierCoreError,
  );
  assert.throws(
    () =>
      dispatchPkceVerifier({
        space_id: "",
        method: "pkce_verifier_judgement",
        params: facts(43),
      }),
    PkceVerifierCoreError,
  );
  assert.throws(() => call({ ...facts(43), alpha: 42 }),
    PkceVerifierCoreError);
  assert.throws(
    () =>
      dispatchPkceVerifier({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    PkceVerifierCoreError,
  );
});

test("weak verifier refused (pkce-check-d)", () => {
  assert.deepEqual(
    call({ ...facts(43), distinct: 1, period: 1 }),
    { action: "reject" });
  assert.deepEqual(
    call({ ...facts(44), distinct: 2, period: 2 }),
    { action: "reject" });
  assert.deepEqual(
    call({ ...facts(48), distinct: 16, period: 16 }),
    { action: "reject" });
  assert.deepEqual(
    call({ ...facts(44), distinct: 22, period: 22 }),
    { action: "reject" });
  assert.deepEqual(
    call({ ...facts(43), distinct: 43, predictable: 43 }),
    { action: "reject" });
  // pkce-check-h: truncated repeat period > len/2 rejects,
  // not bad_facts.
  assert.deepEqual(
    call({ ...facts(86), distinct: 39, period: 51 }),
    { action: "reject" });
  assert.throws(
    () => call({ ...facts(43), distinct: 44 }),
    PkceVerifierCoreError);
});
