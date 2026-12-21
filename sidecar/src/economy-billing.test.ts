import assert from "node:assert/strict";
import test from "node:test";
import { dispatchEconomyBilling } from "./economy-billing.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchEconomyBilling({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

const num = (value: number) => ({ status: "ok", value });

test("budget reserve judgement: blocked, non-positive, over available", () => {
  assert.deepEqual(
    call("budget_reserve", {
      blocked: true, amount: num(5), total: num(10), consumed: num(0),
      reserved_values: [],
    }),
    { accepted: false });
  assert.deepEqual(
    call("budget_reserve", {
      blocked: false, amount: num(0), total: num(10), consumed: num(0),
      reserved_values: [],
    }),
    { accepted: false });
  assert.deepEqual(
    call("budget_reserve", {
      blocked: false, amount: num(6), total: num(10), consumed: num(2),
      reserved_values: [num(3)],
    }),
    { accepted: false });
  assert.deepEqual(
    call("budget_reserve", {
      blocked: false, amount: num(5), total: num(10), consumed: num(2),
      reserved_values: [num(3)],
    }),
    { accepted: true });
});

test("cache ratios: first prefix hit wins, default otherwise", () => {
  const hits = [false, true, false, false, false, false, false, false];
  assert.deepEqual(call("cache_ratios", { prefix_hits: hits }),
    { read_ratio: 0.02, write_ratio: 1 });
  assert.deepEqual(
    call("cache_ratios", { prefix_hits: hits.map(() => false) }),
    { read_ratio: 0.1, write_ratio: 1.25 });
});

test("price: unknown model is null cost, never zero", () => {
  const out = call("price", {
    entry_kind: "missing",
    prefix_hits: [false, false, false, false, false, false, false, false],
    tokens_in: num(1000), tokens_out: num(1000),
    cache_read: num(0), cache_write: num(0),
  });
  assert.equal(out.cost, null);
  assert.equal(out.unknown, true);
});

test("space guard refuses cross-space payload claim", () => {
  assert.throws(
    () =>
      dispatchEconomyBilling({
        space_id: "global_legacy",
        method: "cache_ratios",
        params: {
          prefix_hits: [],
          economy_billing_space_id: "space-2",
        },
      }),
    /space/,
  );
});
