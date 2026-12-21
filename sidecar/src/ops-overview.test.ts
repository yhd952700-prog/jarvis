import assert from "node:assert/strict";
import test from "node:test";

import { dispatchOpsOverview, OpsOverviewCoreError } from "./ops-overview.ts";

const fact = (value: unknown) => {
  if (value === null || value === undefined)
    return { kind: "null", value: null, truthy: false };
  if (typeof value === "boolean")
    return { kind: "bool", value, truthy: value };
  if (typeof value === "number")
    return Number.isInteger(value)
      ? { kind: "int", value: String(value), truthy: value !== 0 }
      : { kind: "float", value, truthy: value !== 0 };
  if (typeof value === "string")
    return { kind: "string", value, truthy: value.length > 0 };
  return { kind: "other", value: null, truthy: true };
};

const layer0 = (params: Record<string, unknown>) =>
  dispatchOpsOverview({
    space_id: "global_legacy",
    method: "layer0",
    params,
  }) as any;

test("layer0 four numbers with quirks", () => {
  const out = layer0({
    running: fact(3),
    rows: [
      { is_today: true, total: fact(300), tokens_in: fact(1), tokens_out: fact(2) },
      { is_today: true, total: fact(0), tokens_in: fact(100), tokens_out: fact(50) },
      { is_today: false, total: fact(999), tokens_in: fact(0), tokens_out: fact(0) },
    ],
    events: [
      { is_today: true, outcome: "success", event_type: "task" },
      { is_today: true, outcome: "allow", event_type: "state_change" },
      { is_today: true, outcome: "allowed", event_type: "task" },
      { is_today: true, outcome: "deny", event_type: "task" },
      { is_today: false, outcome: "success", event_type: "task" },
    ],
    pending_counts: { workflow: 1, gate: 1, probation: 5 },
  });
  assert.deepEqual(out, {
    running_bots: "3",
    today_outputs: "2",
    today_tokens: "450",
    pending_approvals: "2",
    error: null,
  });
});

test("layer0 empty events fall back to today row count; int quirks", () => {
  const out = layer0({
    running: fact(" 1_2 "),
    rows: [
      { is_today: true, total: fact(10.9), tokens_in: fact(0), tokens_out: fact(0) },
      { is_today: true, total: fact(null), tokens_in: fact(true), tokens_out: fact("4") },
    ],
    events: [],
    pending_counts: { workflow: 0, gate: 0, probation: 3 },
  });
  assert.equal(out.running_bots, "12");
  assert.equal(out.today_outputs, "2");
  assert.equal(out.today_tokens, "15");
  assert.equal(out.pending_approvals, "0");
});

test("layer0 conversion error is reported, running first", () => {
  const out = layer0({
    running: fact("nope"),
    rows: [
      { is_today: true, total: fact([]), tokens_in: fact(0), tokens_out: fact(0) },
    ],
    events: [],
    pending_counts: { workflow: 0, gate: 0 },
  });
  assert.equal(out.error, "ValueError");
});

test("inbox dedup within kind then across gate/probation", () => {
  const out = dispatchOpsOverview({
    space_id: "global_legacy",
    method: "inbox",
    params: {
      entries: [
        { kind: "workflow", id_code: 0 },
        { kind: "workflow", id_code: 0 },
        { kind: "workflow", id_code: 1 },
        { kind: "gate", id_code: 2 },
        { kind: "gate", id_code: 2 },
        { kind: "probation", id_code: 2 },
        { kind: "probation", id_code: 3 },
        { kind: "probation", id_code: 0 },
      ],
    },
  }) as any;
  assert.deepEqual(out.kept, [0, 2, 3, 6, 7]);
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () =>
      dispatchOpsOverview({
        space_id: "global_legacy",
        method: "layer0",
        params: { space_id: "other" },
      }),
    OpsOverviewCoreError,
  );
  assert.throws(
    () =>
      dispatchOpsOverview({ space_id: "", method: "inbox", params: {} }),
    OpsOverviewCoreError,
  );
  assert.throws(
    () =>
      dispatchOpsOverview({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    OpsOverviewCoreError,
  );
});
