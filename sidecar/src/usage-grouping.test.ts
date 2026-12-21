import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchUsageGrouping,
  UsageGroupingCoreError,
} from "./usage-grouping.ts";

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

// Identity codes: 0="" 1="actor-a" 2="goal:1" 3="m1" 4="m2"
// 5="sess-1" 6="task-9" 7="unknown" 8="bot-b"; rank == code here.
const ev = (over: Record<string, unknown> = {}) => ({
  task_seg: 6, task_seg_rank: 6, seg_present: false,
  session: 5, session_rank: 5, session_goal: false,
  session_nonempty: true,
  correlation: 0, correlation_rank: 0, correlation_nonempty: false,
  unknown: 7, unknown_rank: 7,
  bot_workbench: 8, bot_workbench_rank: 8, is_workbench: false,
  actor: 1, actor_rank: 1,
  model: 3, model_rank: 3, model_nonempty: true,
  tokens_in: fact(10), tokens_out: fact(5), cost: fact(1.5),
  ...over,
});

const judge = (method: string, params: Record<string, unknown>) =>
  dispatchUsageGrouping({
    space_id: "global_legacy",
    method,
    params,
  }) as any;

test("group_tasks: task key precedence, dominant model, cost order", () => {
  const out = judge("group_tasks", {
    events: [
      ev({ seg_present: true }),
      ev({ seg_present: true, model: 4, model_rank: 4, cost: null }),
      ev({ session: 2, session_rank: 2, session_goal: true, cost: fact(9) }),
      ev({
        session: 0, session_rank: 0, session_nonempty: false,
        correlation: 0, correlation_nonempty: false, cost: fact(0.25),
      }),
    ],
  });
  assert.equal(out.error, null);
  // cost desc, unpriced (task-9 has an unpriced row) sinks last
  assert.deepEqual(out.items.map((i: any) => i.task), [2, 7, 6]);
  assert.equal(out.items[0].source, "goal_session");
  assert.equal(out.items[1].source, "unknown");
  const task9 = out.items[2];
  assert.equal(task9.source, "correlation_task");
  assert.equal(task9.calls, 2);
  assert.equal(task9.tokens_in, "20");
  assert.equal(task9.model, 3); // tie 1-1, rank order wins
  assert.deepEqual(task9.models, [3, 4]);
  assert.equal(task9.cost, null);
  assert.equal(task9.cost_known_part, "1.5");
  assert.equal(task9.cost_complete, false);
  assert.equal(task9.pricing_status, "unknown_price");
  assert.deepEqual(task9.unknown_models, [4]);
});

test("group_bots: workbench session attribution, bot rank order", () => {
  const out = judge("group_bots", {
    events: [
      ev({ is_workbench: true }),
      ev({}),
      ev({ is_workbench: true, cost: null, model: 0, model_rank: 0, model_nonempty: false }),
    ],
  });
  assert.deepEqual(out.items.map((i: any) => i.bot), [1, 8]);
  assert.equal(out.items[0].source, "actor");
  assert.equal(out.items[1].source, "workbench_session");
  assert.equal(out.items[1].calls, 2);
  // empty model unpriced: no unknown model name, still incomplete?
  // old rule: complete = no unknown_models, so empty model stays priced
  assert.equal(out.items[1].cost_complete, true);
  assert.equal(out.items[1].cost, "1.5");
});

test("rollup: round half even 6, unknown models sorted dedup", () => {
  const out = judge("rollup", {
    events: [
      ev({ cost: fact(0.1234565) }),
      ev({ cost: null, model: 4, model_rank: 4 }),
      ev({ cost: null, model: 4, model_rank: 4 }),
      ev({ cost: null, model: 3, model_rank: 3 }),
    ],
  });
  assert.equal(out.cost, null);
  assert.deepEqual(out.unknown_models, [3, 4]);
  const priced = judge("rollup", { events: [ev({ cost: fact("2.5") })] });
  assert.equal(priced.cost, "2.5");
  assert.equal(priced.pricing_status, "priced");
  const bad = judge("rollup", { events: [ev({ cost: fact("x") })] });
  assert.equal(bad.error, "ValueError");
});

test("tokens conversion quirks keep Python error class", () => {
  const out = judge("group_tasks", {
    events: [ev({ tokens_in: fact("12"), tokens_out: fact(3.9) })],
  });
  assert.equal(out.items[0].tokens_in, "12");
  assert.equal(out.items[0].tokens_out, "3");
  const bad = judge("group_tasks", {
    events: [ev({ tokens_in: fact("x") })],
  });
  assert.equal(bad.error, "ValueError");
  const falsy = judge("group_tasks", {
    events: [ev({ tokens_in: fact(null), tokens_out: fact("") })],
  });
  assert.equal(falsy.items[0].total_tokens, "0");
});

test("bot_ids and model_group and model_calls", () => {
  const ids = judge("bot_ids", {
    events: [ev({ is_workbench: true }), ev({})],
  });
  assert.deepEqual(ids.bots, [8, 1]);
  const grouped = judge("model_group", {
    events: [ev({}), ev({ model: 4, model_rank: 4, cost: null })],
  });
  assert.equal(grouped.calls, 2);
  assert.equal(grouped.tokens_in, "20");
  assert.deepEqual(grouped.by_model.map((i: any) => i.model), [3, 4]);
  assert.equal(grouped.rollup.cost_complete, false);
  const calls = judge("model_calls", { events: [ev({}), ev({})] });
  assert.deepEqual(calls.items, [{ model: 3, calls: 2 }]);
});

test("space guard refuses mismatched payload space", () => {
  assert.throws(
    () =>
      dispatchUsageGrouping({
        space_id: "global_legacy",
        method: "rollup",
        params: { space_id: "other", events: [] },
      }),
    UsageGroupingCoreError,
  );
  assert.throws(
    () =>
      dispatchUsageGrouping({
        space_id: "",
        method: "rollup",
        params: { events: [] },
      }),
    UsageGroupingCoreError,
  );
});
