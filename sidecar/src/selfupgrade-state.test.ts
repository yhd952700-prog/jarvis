import assert from "node:assert/strict";
import test from "node:test";

import { dispatchSelfupgradeState } from "./selfupgrade-state.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchSelfupgradeState({
    space_id: "global_legacy",
    method,
    params,
  });
}

const num = (value: number) => ({ value });
const text = (value: string) => ({ kind: "text", text: value });

test("recover: transient state counts one failure, FAILED below cap", () => {
  assert.deepEqual(
    call("recover", {
      state: text("INSTALL"),
      consecutive_failures: num(0),
      max_consecutive_failures: num(3),
    }),
    { recovered: true, state: "FAILED", consecutive_failures: 1 },
  );
  for (const state of [
    "REQUESTED",
    "PREFLIGHT",
    "GATES",
    "PACKAGE",
    "INSTALL",
    "SMOKE",
  ]) {
    assert.equal(
      call("recover", {
        state: text(state),
        consecutive_failures: num(1),
        max_consecutive_failures: num(3),
      }).recovered,
      true,
    );
  }
});

test("recover: reaching the cap locks, non-transient is a no-op", () => {
  assert.deepEqual(
    call("recover", {
      state: text("GATES"),
      consecutive_failures: num(2),
      max_consecutive_failures: num(3),
    }),
    { recovered: true, state: "LOCKED", consecutive_failures: 3 },
  );
  for (const state of [
    "IDLE",
    "DONE",
    "ROLLED_BACK",
    "FAILED",
    "LOCKED",
    "BLOCKED_ENV",
    "BOGUS",
    "",
  ]) {
    assert.deepEqual(
      call("recover", {
        state: text(state),
        consecutive_failures: num(0),
        max_consecutive_failures: num(3),
      }),
      { recovered: false, state: null, consecutive_failures: null },
    );
  }
  // Non-string hashable state is never transient (Python set
  // membership); unhashable state refuses (Python raised TypeError).
  assert.equal(
    call("recover", {
      state: { kind: "other" },
      consecutive_failures: num(0),
      max_consecutive_failures: num(3),
    }).recovered,
    false,
  );
  assert.throws(
    () =>
      call("recover", {
        state: { kind: "unhashable" },
        consecutive_failures: num(0),
        max_consecutive_failures: num(3),
      }),
    /malformed/,
  );
});

test("failure: increments, locks at cap, event name follows", () => {
  assert.deepEqual(
    call("failure", {
      consecutive_failures: num(0),
      max_consecutive_failures: num(3),
    }),
    { state: "FAILED", consecutive_failures: 1, event: "failure" },
  );
  assert.deepEqual(
    call("failure", {
      consecutive_failures: num(2),
      max_consecutive_failures: num(3),
    }),
    { state: "LOCKED", consecutive_failures: 3, event: "locked" },
  );
  // Already past the cap stays locked; cap 0 locks on first failure;
  // bool counts as 1/0 (Python semantics).
  assert.equal(
    call("failure", {
      consecutive_failures: num(9),
      max_consecutive_failures: num(3),
    }).state,
    "LOCKED",
  );
  assert.equal(
    call("failure", {
      consecutive_failures: num(0),
      max_consecutive_failures: num(0),
    }).state,
    "LOCKED",
  );
  assert.equal(
    call("failure", {
      consecutive_failures: { bool: true },
      max_consecutive_failures: num(3),
    }).consecutive_failures,
    2,
  );
  // nan never reaches the cap; non-numeric refuses.
  assert.equal(
    call("failure", {
      consecutive_failures: { special: "nan" },
      max_consecutive_failures: num(3),
    }).state,
    "FAILED",
  );
  assert.throws(
    () =>
      call("failure", {
        consecutive_failures: { other: true },
        max_consecutive_failures: num(3),
      }),
    /malformed/,
  );
});

test("enter: only the twelve known states are valid", () => {
  for (const state of [
    "IDLE",
    "REQUESTED",
    "PREFLIGHT",
    "GATES",
    "PACKAGE",
    "INSTALL",
    "SMOKE",
    "DONE",
    "ROLLED_BACK",
    "FAILED",
    "LOCKED",
    "BLOCKED_ENV",
  ]) {
    assert.deepEqual(
      call("enter", { state: text(state), detail_present: false }),
      { valid: true, set_last_error: false },
    );
    assert.deepEqual(
      call("enter", { state: text(state), detail_present: true }),
      { valid: true, set_last_error: true },
    );
  }
  for (const state of [text("bogus"), text(""), { kind: "other" }, { kind: "unhashable" }]) {
    assert.equal(
      call("enter", { state, detail_present: true }).valid,
      false,
    );
  }
});

test("success and unlock verdicts", () => {
  assert.deepEqual(call("success", {}), {
    state: "DONE",
    consecutive_failures: 0,
    event: "success",
  });
  assert.deepEqual(call("unlock", { reason_present: true }), {
    valid: true,
    state: "IDLE",
    consecutive_failures: 0,
    event: "unlock",
  });
  assert.equal(call("unlock", { reason_present: false }).valid, false);
});

test("space guard and unknown method refuse", () => {
  assert.throws(
    () =>
      dispatchSelfupgradeState({
        space_id: "global_legacy",
        method: "success",
        params: { selfupgrade_state_space_id: "other-space" },
      }),
    /space/,
  );
  assert.throws(() => call("bogus", {}), /unknown/);
  assert.throws(
    () =>
      dispatchSelfupgradeState({
        space_id: "",
        method: "success",
        params: {},
      }),
    /space_id/,
  );
});
