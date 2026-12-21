import assert from "node:assert/strict";
import test from "node:test";

import { dispatchBalanceAlerts, BalanceAlertsCoreError } from "./balance-alerts.ts";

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

const judge = (params: Record<string, unknown>) =>
  dispatchBalanceAlerts({
    space_id: "global_legacy",
    method: "judge",
    params,
  }) as any;

test("balance alerts aggregation, ratio and threshold", () => {
  const out = judge({
    mode: "rows",
    rows: [
      { code: 1, rank: 1, cost: fact(40) },
      { code: 1, rank: 1, cost: fact(50.5) },
      { code: 0, rank: 0, cost: fact(null) },
      { code: 0, rank: 0, cost: fact(10) },
    ],
    configured: [
      { code: 1, rank: 1, alert_ratio: fact(0.85), spend_cap: fact(100), auto_recharge: false },
      { code: 2, rank: 2, alert_ratio: fact(0.5), spend_cap: fact(null), auto_recharge: true },
    ],
    spends: [],
  });
  assert.equal(out.count, 3);
  assert.equal(out.alerting, 1);
  assert.deepEqual(
    out.items.map((i: any) => [i.code, i.used_ratio, i.alert, i.pricing_status, i.spend]),
    [
      [0, null, false, "unknown", "10"],
      [1, "0.905", true, "priced", "90.5"],
      [2, null, false, "unknown", null],
    ],
  );
  assert.equal(out.items[2].auto_recharge, true);
  assert.equal(out.items[2].auto_recharge_executed, false);
});

test("provided spends quirks: round half even, cap gates", () => {
  const out = judge({
    mode: "spends",
    rows: [],
    configured: [
      { code: 0, rank: 0, alert_ratio: fact(0.1563), spend_cap: fact(32), auto_recharge: false },
      { code: 1, rank: 1, alert_ratio: fact(0.85), spend_cap: fact(0), auto_recharge: false },
      { code: 2, rank: 2, alert_ratio: fact(0.85), spend_cap: fact("100"), auto_recharge: false },
    ],
    spends: [
      { code: 0, rank: 0, cost: fact(5), cost_complete_truthy: true },
      { code: 1, rank: 1, cost: fact(999), cost_complete_truthy: true },
      { code: 2, rank: 2, cost: fact("90"), cost_complete_truthy: false },
    ],
  });
  // round(5/32, 4) = round(0.15625, 4) = 0.1562 (half even), below 0.1563
  assert.equal(out.items[0].used_ratio, "0.1562");
  assert.equal(out.items[0].alert, false);
  assert.equal(out.items[1].used_ratio, null);
  assert.equal(out.items[2].used_ratio, "0.9");
  assert.equal(out.items[2].alert, true);
  assert.equal(out.items[2].pricing_status, "unknown");
});

test("aggregation conversion error empties spend map", () => {
  const out = judge({
    mode: "rows",
    rows: [{ code: 0, rank: 0, cost: fact("nope") }],
    configured: [
      { code: 1, rank: 1, alert_ratio: fact(0.85), spend_cap: fact(100), auto_recharge: false },
    ],
    spends: [],
  });
  assert.equal(out.count, 1);
  assert.equal(out.items[0].code, 1);
  assert.equal(out.items[0].spend, null);
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () =>
      dispatchBalanceAlerts({
        space_id: "global_legacy",
        method: "judge",
        params: { space_id: "other" },
      }),
    BalanceAlertsCoreError,
  );
  assert.throws(
    () =>
      dispatchBalanceAlerts({ space_id: "", method: "judge", params: {} }),
    BalanceAlertsCoreError,
  );
  assert.throws(
    () =>
      dispatchBalanceAlerts({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    BalanceAlertsCoreError,
  );
});
