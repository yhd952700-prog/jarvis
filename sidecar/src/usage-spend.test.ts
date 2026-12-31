import assert from "node:assert/strict";
import test from "node:test";
import { dispatchUsageSpend } from "./usage-spend.ts";

const priced = (v: number) => ({ t: "value", v });
const tok = (v: string) => ({ t: "value", v });
const row = (over: Record<string, unknown> = {}) => ({
  cost: priced(1.5), tokens_in: tok("10"), tokens_out: tok("5"),
  ...over,
});

function call(method: string, params: Record<string, unknown>) {
  return dispatchUsageSpend({
    space_id: "global_legacy", method, params,
  }) as Record<string, any>;
}

test("bucket known part unpriced never zero-filled", () => {
  const out = call("bucket", {
    rows: [row(), row({ cost: { t: "unpriced" } })],
  });
  assert.equal(out.error, null);
  assert.equal(out.calls, 2);
  assert.equal(out.tokens_in, "20");
  assert.equal(out.tokens_out, "10");
  assert.equal(out.cost_known_part, "1.5");
  assert.equal(out.cost, null);
  assert.equal(out.cost_complete, false);
  assert.equal(out.unpriced_rows, 1);
});

test("bucket complete cost rounds half-even", () => {
  const out = call("bucket", { rows: [row({ cost: priced(0.1234565) })] });
  assert.equal(out.cost_complete, true);
  assert.equal(out.cost, out.cost_known_part);
});

test("spend daily weekly monthly total order", () => {
  const ev = (day: number, rank: number, cost: number) => row({
    cost: priced(cost),
    day_index: day, day_rank: rank,
    week_index: 0, week_rank: 0,
    month_index: 0, month_rank: 0,
  });
  const out = call("spend", { rows: [ev(1, 1, 2), ev(0, 0, 1)] });
  assert.equal(out.error, null);
  assert.deepEqual(out.daily.map((d: any) => d.index), [0, 1]);
  assert.equal(out.weekly[0].cost_known_part, "3");
  assert.equal(out.total.calls, 2);
  assert.equal(out.rows_without_date, 0);
});

test("model share unknown price and ordering", () => {
  const ev = (model: number, rank: number, cost: unknown) => row({
    cost, model_index: model, model_rank: rank,
  });
  const out = call("model_share", {
    rows: [
      ev(0, 0, priced(1)),
      ev(1, 1, priced(3)),
      ev(1, 1, { t: "unpriced" }),
    ],
  });
  assert.equal(out.error, null);
  assert.equal(out.models[0].index, 1);
  assert.equal(out.models[0].share_pct, null);
  assert.equal(out.models[0].pricing_status, "unknown_price");
  assert.equal(out.models[1].share_pct, "25");
  assert.equal(out.models[1].pricing_status, "priced");
});

test("employee load open order and usage rollup", () => {
  const out = call("employee_load", {
    tasks: [
      { assignee_index: 0, assignee_rank: 0, open: true,
        running: true, completed: false, failed: false },
      { assignee_index: 1, assignee_rank: 1, open: false,
        running: false, completed: true, failed: false },
    ],
    events: [row({ bot_index: 1, bot_rank: 1 })],
  });
  assert.equal(out.error, null);
  assert.equal(out.rows[0].index, 0);
  assert.equal(out.rows[0].open, 1);
  assert.equal(out.rows[1].usage_calls, 1);
  assert.equal(out.rows[1].usage_tokens, "15");
  assert.equal(out.rows[1].usage_cost_known_part, "1.5");
});

test("space mismatch refused", () => {
  assert.throws(
    () => dispatchUsageSpend({
      space_id: "global_legacy", method: "bucket",
      params: { rows: [], space_id: "other" },
    }),
    /space/);
});
