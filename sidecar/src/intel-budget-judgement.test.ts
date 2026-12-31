import assert from "node:assert/strict";
import test from "node:test";

import { dispatchIntelBudget } from "./intel-budget-judgement.ts";

function call(method: string, params: Record<string, unknown> = {}) {
  return dispatchIntelBudget({
    space_id: "global_legacy",
    method,
    params,
  });
}

test("reserve gate: exhausted returns false, else increment plan", () => {
  assert.deepEqual(
    call("reserve_gate", { kind: "repo", exhausted: true }),
    { action: "return", value: false },
  );
  assert.deepEqual(
    call("reserve_gate", { kind: "repo", exhausted: false }),
    {
      action: "increment",
      field: "repos_reserved",
      by: 1,
      value: true,
    },
  );
  assert.deepEqual(
    call("reserve_gate", { kind: "api", exhausted: false }),
    {
      action: "increment",
      field: "api_calls_used",
      by: 1,
      value: true,
    },
  );
});

test("reserve gate: probe errors re-raised in old order", () => {
  assert.deepEqual(
    call("reserve_gate", {
      kind: "repo",
      used_error: "RuntimeError",
      max_error: "ValueError",
      cmp_error: "TypeError",
      exhausted: true,
    }),
    { action: "raise", source: "used" },
  );
  assert.deepEqual(
    call("reserve_gate", {
      kind: "repo",
      max_error: "ValueError",
      cmp_error: "TypeError",
    }),
    { action: "raise", source: "max" },
  );
  assert.deepEqual(
    call("reserve_gate", { kind: "api", cmp_error: "TypeError" }),
    { action: "raise", source: "cmp" },
  );
  assert.throws(
    () => call("reserve_gate", { kind: "nope" }),
    /unknown intel budget kind/,
  );
});

test("consume gates: negative, over quota, assign", () => {
  assert.deepEqual(
    call("consume_negative_gate", { negative: true }),
    { action: "raise_negative" },
  );
  assert.deepEqual(
    call("consume_negative_gate", { negative: false }),
    { action: "proceed" },
  );
  assert.deepEqual(
    call("consume_negative_gate", {
      cmp_error: "TypeError",
      negative: true,
    }),
    { action: "raise", source: "cmp" },
  );
  assert.deepEqual(
    call("consume_over_gate", { over: true }),
    { action: "raise_quota" },
  );
  assert.deepEqual(
    call("consume_over_gate", { over: false }),
    { action: "apply_consumption" },
  );
  for (const [key, source] of [
    ["used_error", "used"],
    ["add_error", "add"],
    ["max_error", "max"],
    ["cmp_error", "cmp"],
  ] as const) {
    assert.deepEqual(
      call("consume_over_gate", { [key]: "TypeError", over: true }),
      { action: "raise", source },
    );
  }
});

test("as_dict shape: key order and error source", () => {
  assert.deepEqual(call("as_dict_plan"), {
    action: "probe",
    keys: [
      "max_repos",
      "repos_reserved",
      "max_api_calls",
      "api_calls_used",
      "max_tokens",
      "tokens_used",
    ],
  });
  assert.deepEqual(call("as_dict_shape", { error_index: null }), {
    action: "shape",
    keys: [
      "max_repos",
      "repos_reserved",
      "max_api_calls",
      "api_calls_used",
      "max_tokens",
      "tokens_used",
    ],
  });
  assert.deepEqual(call("as_dict_shape", { error_index: 3 }), {
    action: "raise",
    source: "api_calls_used",
  });
  assert.throws(
    () => call("as_dict_shape", { error_index: 6 }),
    /error_index/,
  );
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () =>
      dispatchIntelBudget({
        space_id: "global_legacy",
        method: "reserve_gate",
        params: { kind: "repo", space_id: "other" },
      }),
    /space does not match/,
  );
  assert.throws(() => call("nope"), /unknown intel budget method/);
  assert.throws(
    () =>
      dispatchIntelBudget({
        space_id: "",
        method: "reserve_gate",
        params: {},
      }),
    /space_id is required/,
  );
});
