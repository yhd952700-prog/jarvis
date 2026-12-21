import assert from "node:assert/strict";
import test from "node:test";
import { dispatchUsageReport } from "./usage-report.ts";

function fact(kind: string, value: unknown, truthy: boolean) {
  return { kind, value, truthy };
}
const intFact = (v: number) => fact("int", String(v), v !== 0);
const floatFact = (v: number) => fact("float", v, v !== 0);

function event(opts: Record<string, unknown>) {
  return {
    task_seg: 0, task_seg_rank: 0, seg_present: false,
    session: 0, session_rank: 0, session_goal: false,
    session_nonempty: false, correlation: 0, correlation_rank: 0,
    correlation_nonempty: false, unknown: 9, unknown_rank: 9,
    bot_workbench: 0, bot_workbench_rank: 0, is_workbench: false,
    actor: 1, actor_rank: 1, model: 2, model_rank: 2,
    model_nonempty: true,
    tokens_in: intFact(100), tokens_out: intFact(50),
    cost: floatFact(1),
    day_present: true, day_code: 0, day_rank: 0, month_code: 0, month_rank: 0,
    ...opts,
  };
}

function call(params: Record<string, unknown>) {
  return dispatchUsageReport({
    space_id: "global_legacy", method: "report", params,
  }) as Record<string, any>;
}

test("report assembly: buckets, compare, allocation, tips", () => {
  const out = call({
    days: 30, since_rank: 5,
    events: [
      event({}),
      event({
        actor: 3, actor_rank: 3, model: 4, model_rank: 4,
        tokens_in: intFact(200), tokens_out: intFact(100),
        cost: floatFact(3), day_code: 1, day_rank: 1,
      }),
    ],
    prev: [event({ created_rank: 1, cost: floatFact(2),
      tokens_in: intFact(10), tokens_out: intFact(10) }),
      event({ created_rank: 9, cost: floatFact(99) })],
  });
  assert.equal(out.error, null);
  assert.equal(out.current.calls, 2);
  assert.equal(out.current.total_tokens, "450");
  assert.equal(out.current.cost_known_part, "4");
  assert.equal(out.previous.calls, 1);
  assert.equal(out.compare.calls_delta, 1);
  assert.equal(out.compare.cost_known_delta, "2");
  assert.equal(out.daily.length, 2);
  assert.equal(out.allocation_by_bot[1].share_pct, "75");
  assert.equal(out.tip_top_model, 4);
  assert.equal(out.tip_unknown, false);
  assert.equal(out.tip_empty, false);
});

test("empty report: zero forecast basis, empty tip", () => {
  const out = call({ days: 7, since_rank: 0, events: [], prev: [] });
  assert.equal(out.current.calls, 0);
  assert.equal(out.active_days, 1);
  assert.equal(out.forecast_next_30d, "0");
  assert.equal(out.tip_empty, true);
});

test("space mismatch refused", () => {
  assert.throws(
    () => dispatchUsageReport({
      space_id: "global_legacy", method: "report",
      params: { space_id: "other", events: [], prev: [] },
    }),
    /space/);
});
