import assert from "node:assert/strict";
import test from "node:test";

import { dispatchTaskPriority } from "./task-priority-judgement.ts";

function call(method: string, params: Record<string, unknown> = {}) {
  return dispatchTaskPriority({
    space_id: "global_legacy",
    method,
    params,
  });
}

test("normalize none/bool and strict probe", () => {
  assert.deepEqual(call("normalize", { kind: "none_bool" }), {
    action: "probe_strict", variant: "plain",
  });
  assert.deepEqual(
    call("normalize_strict", { variant: "plain", strict: false }),
    { action: "value", value: null },
  );
  assert.deepEqual(
    call("normalize_strict", { variant: "plain", strict: true }),
    { action: "raise_unknown", alias_suffix: false },
  );
  assert.deepEqual(
    call("normalize_strict", { variant: "alias", strict: true }),
    { action: "raise_unknown", alias_suffix: true },
  );
  assert.deepEqual(
    call("normalize_strict", { variant: "alias", strict_error: true }),
    { action: "raise", source: "strict" },
  );
});

test("normalize numeric tiers", () => {
  for (const [value, expected] of [
    [10, "critical"], [9, "critical"], [8.99, "high"], [7, "high"],
    [6.99, "medium"], [4, "medium"], [3.99, "low"], [-5, "low"],
  ] as const) {
    assert.deepEqual(
      call("normalize", { kind: "number", fact: { value } }),
      { action: "value", value: expected },
    );
  }
  assert.deepEqual(
    call("normalize", { kind: "number", fact: { special: "inf" } }),
    { action: "value", value: "critical" },
  );
  assert.deepEqual(
    call("normalize", { kind: "number", fact: { special: "nan" } }),
    { action: "value", value: "low" },
  );
  assert.deepEqual(
    call("normalize", { kind: "number", fact: { error: true } }),
    { action: "raise", source: "float" },
  );
});

test("normalize text tiers and aliases", () => {
  assert.deepEqual(
    call("normalize", { kind: "text", normalized: "urgent" }),
    { action: "value", value: "critical" },
  );
  assert.deepEqual(
    call("normalize", { kind: "text", normalized: "normal" }),
    { action: "value", value: "medium" },
  );
  assert.deepEqual(
    call("normalize", { kind: "text", normalized: "low" }),
    { action: "value", value: "low" },
  );
  assert.deepEqual(
    call("normalize", { kind: "text", normalized: "bogus" }),
    { action: "probe_strict", variant: "alias" },
  );
  assert.deepEqual(
    call("normalize", { kind: "text", text_error: true }),
    { action: "raise", source: "text" },
  );
});

test("effective aging phases", () => {
  assert.deepEqual(call("effective", { phase: "base", normalized: null }), {
    action: "probe_created", base: "medium",
  });
  assert.deepEqual(
    call("effective", {
      phase: "created", base: "low", created: { truthy: false },
    }),
    { action: "done", value: "low" },
  );
  assert.deepEqual(
    call("effective", {
      phase: "created", base: "low", created: { truthy: true },
    }),
    { action: "probe_now", base: "low" },
  );
  assert.deepEqual(
    call("effective", {
      phase: "created", base: "low", created: { error: true },
    }),
    { action: "raise", source: "created_bool" },
  );
  const now = 1800000000;
  assert.deepEqual(
    call("effective", {
      phase: "now", base: "low", now_fact: { value: now },
    }),
    { action: "probe_created_float", base: "low", now_fact: { value: now } },
  );
  // exactly 4h wait promotes one tier
  assert.deepEqual(
    call("effective", {
      phase: "aging", base: "low",
      now_fact: { value: now }, created_fact: { value: now - 14400 },
    }),
    { action: "done", value: "medium" },
  );
  // just under 4h does not
  assert.deepEqual(
    call("effective", {
      phase: "aging", base: "low",
      now_fact: { value: now }, created_fact: { value: now - 14399.5 },
    }),
    { action: "done", value: "low" },
  );
  // capped at critical
  assert.deepEqual(
    call("effective", {
      phase: "aging", base: "low",
      now_fact: { value: now }, created_fact: { value: now - 14400 * 30 },
    }),
    { action: "done", value: "critical" },
  );
  // future created: wait clamped to 0
  assert.deepEqual(
    call("effective", {
      phase: "aging", base: "high",
      now_fact: { value: now }, created_fact: { value: now + 99999 },
    }),
    { action: "done", value: "high" },
  );
  // inf wait: Python inf // 14400 is NaN, int(NaN) ValueError
  assert.deepEqual(
    call("effective", {
      phase: "aging", base: "low",
      now_fact: { special: "inf" }, created_fact: { value: now },
    }),
    { action: "raise_nan_int" },
  );
  // NaN diff: max(0.0, NaN) is 0.0 in Python
  assert.deepEqual(
    call("effective", {
      phase: "aging", base: "low",
      now_fact: { special: "nan" }, created_fact: { value: now },
    }),
    { action: "done", value: "low" },
  );
});

test("sort_key phases", () => {
  assert.deepEqual(
    call("sort_key", { phase: "effective", effective: "high" }),
    { action: "probe_created", neg_rank: -2 },
  );
  assert.deepEqual(
    call("sort_key", {
      phase: "created", neg_rank: -2, created: { truthy: false },
    }),
    { action: "probe_tie", neg_rank: -2, epoch: { special: "inf" } },
  );
  assert.deepEqual(
    call("sort_key", {
      phase: "created", neg_rank: -2, created: { truthy: true },
    }),
    { action: "probe_epoch", neg_rank: -2 },
  );
  assert.deepEqual(
    call("sort_key", {
      phase: "epoch", neg_rank: -2, epoch_fact: { value: 123.5 },
    }),
    { action: "probe_tie", neg_rank: -2, epoch: { value: 123.5 } },
  );
  assert.deepEqual(
    call("sort_key", {
      phase: "epoch", neg_rank: -2, epoch_fact: { error: true },
    }),
    { action: "raise", source: "epoch_float" },
  );
  assert.deepEqual(
    call("sort_key", {
      phase: "tie", neg_rank: -2, epoch: { value: 123.5 }, tie: {},
    }),
    { action: "done", neg_rank: -2, epoch: { value: 123.5 } },
  );
  assert.deepEqual(
    call("sort_key", {
      phase: "tie", neg_rank: -2, epoch: { value: 1 },
      tie: { error: "str" },
    }),
    { action: "raise", source: "tie_str" },
  );
});

test("space guard refuses mismatched payload space", () => {
  assert.throws(
    () => call("normalize", { kind: "none_bool", space_id: "other" }),
    /space/,
  );
});
