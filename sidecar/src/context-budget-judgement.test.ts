import assert from "node:assert/strict";
import test from "node:test";

import {
  ContextBudgetCoreError,
  dispatchContextBudget,
} from "./context-budget-judgement.ts";

function call(
  method: string,
  params: Record<string, unknown> = {},
) {
  return dispatchContextBudget({
    space_id: "global_legacy",
    method,
    params,
  });
}

test("stop and space guard verdicts", () => {
  assert.deepEqual(
    call("trim_plan", { stop: "error", error_source: "get_probe" }),
    { action: "raise", source: "get_probe" });
  assert.throws(
    () => call("trim_plan", { space_id: "other" }),
    ContextBudgetCoreError);
  assert.throws(() => call("nope", {}), ContextBudgetCoreError);
});

test("resolve window precedence", () => {
  assert.deepEqual(
    call("resolve_context_window", { env_state: "ok" }),
    { action: "window", source: "env", window: null, warn: null });
  assert.deepEqual(
    call("resolve_context_window", {
      env_state: "out_of_range",
      configured_is_int: true, configured_positive: true,
    }),
    {
      action: "window", source: "config", window: null,
      warn: "out_of_range",
    });
  assert.deepEqual(
    call("resolve_context_window", {
      env_state: "absent",
      configured_is_int: false, configured_positive: false,
      prefix_hits: [false, false, false, true],
    }),
    {
      action: "window", source: "known", window: 200000,
      warn: null,
    });
  assert.deepEqual(
    call("resolve_context_window", {
      env_state: "absent",
      configured_is_int: true, configured_positive: false,
      prefix_hits: Array(13).fill(false),
    }),
    {
      action: "window", source: "default", window: 8192,
      warn: null,
    });
});

test("deterministic summary layering and dedupe", () => {
  const out = call("deterministic_summary", {
    max_chars_kind: "int", max_chars_value: "20",
    candidates: [
      { layer: "key", msg: 0, eq: 0, len: 8 },
      { layer: "key", msg: 1, eq: 0, len: 8 },
      { layer: "key", msg: 1, eq: 1, len: 30 },
      { layer: "plain", msg: 0, eq: 2, len: 5 },
      { layer: "plain", msg: 1, eq: 0, len: 8 },
    ],
  });
  assert.deepEqual(out, {
    action: "summary",
    parts: [
      { i: 0, take: 8, layer: "key" },
      { i: 2, take: 10, layer: "key" },
    ],
  });
});

test("trim plan selection, fit and exceeded", () => {
  const base = {
    window: "8192", reserve: "1024", budget: "7168",
    base: "10", room: "7158",
    items: [
      { is_dict: true, role_is_user: null },
      { is_dict: true, role_is_user: false },
      { is_dict: true, role_is_user: true },
      { is_dict: true, role_is_user: false },
    ],
    costs: { "2": 5, "3": 5 },
    keep_values: [1, 1],
    required_raw: 1,
    fit_costs: {},
    second_is_dict: [true, true, true, true],
    early_truthy: [false],
    summarize_present: false,
  };
  const out = call("trim_plan", base);
  assert.equal(out.action, "plan");
  assert.deepEqual(out.selected_indices, [2, 3]);
  assert.equal(out.dropped_turns, 1);
  assert.equal(out.summary_mode, "deterministic");
  assert.deepEqual(
    call("trim_plan", { ...base, base: "8000" }),
    { action: "exceeded", window: "8192", needed: "9024" });
});

test("trim finish shortening and counts", () => {
  assert.deepEqual(
    call("trim_finish", {
      allowed: "0", summary_truthy: true,
    }),
    { action: "finish", mode: "empty", take: 0 });
  assert.deepEqual(
    call("trim_finish", {
      allowed: "3", summary_truthy: true,
      summary_estimate: 10, summary_len: 10,
      probes: [[5, 5], [2, 2], [3, 3], [4, 4]],
    }),
    { action: "finish", mode: "cut", take: 3 });
  assert.deepEqual(
    call("trim_counts", {
      base: "10", used: "20", summary_block_estimate: "5",
    }),
    { action: "counts", estimated: "35", summary_tokens: "5" });
});
