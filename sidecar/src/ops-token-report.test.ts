import assert from "node:assert/strict";
import test from "node:test";

import { dispatchOpsTokenReport } from "./ops-token-report.ts";

function call(method: string, params: Record<string, unknown> = {}) {
  return dispatchOpsTokenReport({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

const num = (v: number) => ({ t: "number", v });
const none = { t: "none" };
function row(over: Record<string, unknown> = {}) {
  return {
    bot: 0, bot_rank: 0, model: 0, day_rank: 1,
    total_tokens: num(100), tokens_in: none, tokens_out: none,
    cost: num(0.5), estimated: false, ...over,
  };
}

test("unit_cost buckets, unknown cost never zero, bot rank order", () => {
  const out = call("unit_cost", { rows: [
    row({ bot: 1, bot_rank: 1, total_tokens: num(300), cost: none }),
    row({ total_tokens: none, tokens_in: num(10), tokens_out: num(30) }),
    row({ total_tokens: num(60), cost: num(0.25) }),
  ] });
  assert.equal(out.count, 2);
  const items = out.items as Record<string, unknown>[];
  assert.equal(items[0].bot, 0);
  assert.equal(items[0].total_tokens, 100);
  assert.equal(items[0].cost, 0.75);
  assert.equal(items[0].tokens_per_output, 50);
  assert.equal(items[1].cost, null);
  assert.equal(items[1].cost_complete, false);
  assert.equal(items[1].cost_per_output, null);
});

test("weekly window, waste points, ranking suggestion", () => {
  const rows = [
    row({ day_rank: 0, total_tokens: num(999) }),
    row({ estimated: true, total_tokens: num(21000) }),
    row({ estimated: true, total_tokens: num(21000) }),
    row({ estimated: true, total_tokens: num(21000) }),
    row({ bot: 1, bot_rank: 1, model: 1, total_tokens: num(100) }),
  ];
  const out = call("weekly", { rows, start_rank: 1, end_rank: 2 });
  assert.equal(out.total_tokens, 63100);
  const points = (out.waste_points as Record<string, unknown>[])
    .map((p) => p.point);
  assert.deepEqual(points,
    ["estimated_usage_share_high", "high_tokens_per_call"]);
  const rank = call("ranking", { rows: rows.slice(1) });
  const suggestions = rank.suggestions as Record<string, unknown>[];
  assert.equal(suggestions.length, 1);
  assert.equal(suggestions[0].bot, 0);
  assert.equal(rank.automatic_action_taken, false);
});

test("invalid facts and space claims fail closed", () => {
  assert.throws(
    () => call("unit_cost", { rows: [row({ total_tokens: { t: "str" } })] }),
    /ops_report_invalid|must be a finite number/,
  );
  assert.throws(
    () => call("unit_cost", { rows: [row({ cost: { t: "bool" } })] }),
    /must be a finite number/,
  );
  assert.throws(
    () => dispatchOpsTokenReport({
      space_id: "global_legacy", method: "unit_cost",
      params: { rows: [], ops_space_id: "other" },
    }),
    /does not match/,
  );
  assert.throws(() => call("nope"), /unknown ops token report method/);
});
