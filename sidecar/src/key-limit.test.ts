import assert from "node:assert/strict";
import test from "node:test";

import { dispatchKeyLimit, KeyLimitCoreError } from "./key-limit.ts";

function evaluate(params: Record<string, unknown>) {
  return dispatchKeyLimit({
    space_id: "global_legacy",
    method: "evaluate",
    params,
  });
}

const base = {
  status: "active",
  allowed_models: ["stub-model"],
  model: "stub-model",
  spend_cap: null,
  period_days: 30,
};

test("active in-scope key without cap allows", () => {
  assert.deepEqual(evaluate(base), { status: "allow" });
});

test("revoked blocks before scope and spend", () => {
  assert.deepEqual(
    evaluate({ ...base, status: "revoked", model: "other", spend_cap: 1 }),
    { status: "block", code: "KEY_REVOKED" },
  );
});

test("out of scope blocks; empty allowed list restricts nothing", () => {
  assert.deepEqual(evaluate({ ...base, model: "other" }), {
    status: "block",
    code: "KEY_MODEL_OUT_OF_SCOPE",
  });
  assert.deepEqual(
    evaluate({ ...base, allowed_models: [], model: "anything" }),
    { status: "allow" },
  );
  assert.deepEqual(evaluate({ ...base, allowed_models: null }), {
    status: "allow",
  });
});

test("empty requested model skips the scope check", () => {
  assert.deepEqual(evaluate({ ...base, model: "" }), { status: "allow" });
});

test("cap without cost fact asks for the ledger read (phase one)", () => {
  assert.deepEqual(evaluate({ ...base, spend_cap: 0.5 }), {
    status: "need_spend",
  });
});

test("spend at cap blocks with transition; under cap allows", () => {
  assert.deepEqual(evaluate({ ...base, spend_cap: 0.5, cost: 0.5 }), {
    status: "block",
    code: "KEY_SPEND_LIMIT_EXCEEDED",
    cost: 0.5,
    spend_cap: 0.5,
    period_days: 30,
    transition: true,
  });
  assert.deepEqual(evaluate({ ...base, spend_cap: 0.5, cost: 0.49 }), {
    status: "allow",
  });
});

test("already limit_exceeded blocks without a new transition", () => {
  const verdict = evaluate({
    ...base,
    status: "limit_exceeded",
    spend_cap: 0.5,
    cost: 2,
  });
  assert.equal(verdict.code, "KEY_SPEND_LIMIT_EXCEEDED");
  assert.equal(verdict.transition, false);
});

test("unknown cost never blocks on spend and is not zero", () => {
  assert.deepEqual(evaluate({ ...base, spend_cap: 0.5, cost: null }), {
    status: "allow",
  });
});

test("malformed facts fail closed, never allow", () => {
  for (
    const params of [
      { ...base, status: "" },
      { ...base, status: 3 },
      { ...base, model: null },
      { ...base, allowed_models: "stub-model" },
      { ...base, allowed_models: [3] },
      { ...base, spend_cap: -1 },
      { ...base, spend_cap: Number.NaN },
      { ...base, spend_cap: 1, cost: -0.1 },
      { ...base, period_days: 0 },
      { ...base, period_days: 1.5 },
    ]
  ) {
    assert.throws(
      () => evaluate(params),
      (error: unknown) =>
        error instanceof KeyLimitCoreError &&
        error.reason === "key_limit_invalid",
    );
  }
});

test("space guard refuses a payload claiming another space", () => {
  assert.throws(
    () =>
      dispatchKeyLimit({
        space_id: "global_legacy",
        method: "evaluate",
        params: { ...base, key_limit_space_id: "space-other" },
      }),
    (error: unknown) =>
      error instanceof KeyLimitCoreError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchKeyLimit({ space_id: "", method: "evaluate", params: base }),
    (error: unknown) =>
      error instanceof KeyLimitCoreError &&
      error.reason === "space_missing",
  );
});

test("unknown method refuses", () => {
  assert.throws(
    () =>
      dispatchKeyLimit({
        space_id: "global_legacy",
        method: "revoke",
        params: base,
      }),
    (error: unknown) =>
      error instanceof KeyLimitCoreError &&
      error.reason === "unknown_method",
  );
});
