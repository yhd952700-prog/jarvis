import assert from "node:assert/strict";
import test from "node:test";
import { dispatchAggregateResult } from "./aggregate-result.ts";

function task(over: Record<string, unknown> = {}) {
  return {
    completed: false,
    cancelled: false,
    metadata_error: "",
    label_error: false,
    result_error: "",
    tokens_in: { kind: "int", text: "0" },
    tokens_out: { kind: "int", text: "0" },
    model_error: false,
    ...over,
  };
}

function aggregate(params: Record<string, unknown>) {
  return dispatchAggregateResult({
    space_id: "global_legacy",
    method: "aggregate",
    params,
  }) as Record<string, unknown>;
}

const totals = {
  tokens_in: { kind: "int", text: "0" },
  tokens_out: { kind: "int", text: "0" },
  calls: { kind: "int", text: "0" },
};

test("statuses, counts and overall judgement", () => {
  const out = aggregate({
    usage_error: "",
    by_label_error: false,
    tasks: [
      task({ completed: true, tokens_in: { kind: "str", text: " 1_2 " } }),
      task({ cancelled: true }),
      task({}),
    ],
    totals,
  });
  assert.equal(out.overall, "partial");
  assert.equal(out.completed, 1);
  assert.equal(out.skipped, 1);
  assert.equal(out.failed, 1);
  assert.deepEqual(out.items, [
    { status: "completed", tokens_in: "12", tokens_out: "0" },
    { status: "skipped", tokens_in: "0", tokens_out: "0" },
    { status: "failed", tokens_in: "0", tokens_out: "0" },
  ]);
});

test("empty and all-completed overall", () => {
  assert.equal(
    aggregate({ usage_error: "", by_label_error: false, tasks: [], totals })
      .overall,
    "failed",
  );
  assert.equal(
    aggregate({
      usage_error: "",
      by_label_error: false,
      tasks: [task({ completed: true })],
      totals,
    }).overall,
    "completed",
  );
});

test("old error order: usage, by_label, metadata, result, tokens, totals", () => {
  const bad = { kind: "str", text: "x" };
  assert.deepEqual(
    aggregate({
      usage_error: "attribute",
      by_label_error: true,
      tasks: [task({ tokens_in: bad })],
      totals,
    }).error,
    { code: "attribute", task_index: -1 },
  );
  assert.deepEqual(
    aggregate({
      usage_error: "",
      by_label_error: true,
      tasks: [task({ metadata_error: "attribute" })],
      totals,
    }).error,
    { code: "attribute", task_index: 0 },
  );
  assert.deepEqual(
    aggregate({
      usage_error: "",
      by_label_error: false,
      tasks: [task({ completed: true, metadata_error: "attribute" })],
      totals,
    }).error,
    { code: "attribute", task_index: 0 },
  );
  assert.deepEqual(
    aggregate({
      usage_error: "",
      by_label_error: false,
      tasks: [task({ result_error: "value", tokens_in: bad })],
      totals,
    }).error,
    { code: "value", task_index: 0 },
  );
  assert.deepEqual(
    aggregate({
      usage_error: "",
      by_label_error: false,
      tasks: [task({ tokens_in: bad })],
      totals: { ...totals, tokens_in: bad },
    }).error,
    { code: "value", task_index: 0 },
  );
  assert.deepEqual(
    aggregate({
      usage_error: "",
      by_label_error: false,
      tasks: [],
      totals: { ...totals, calls: { kind: "float", text: "inf" } },
    }).error,
    { code: "overflow", task_index: -1 },
  );
});

test("space guard refuses cross-space claim", () => {
  assert.throws(
    () =>
      dispatchAggregateResult({
        space_id: "global_legacy",
        method: "aggregate",
        params: { space_id: "other", tasks: [], totals },
      }),
    /space/,
  );
});
