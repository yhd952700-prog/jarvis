import assert from "node:assert/strict";
import test from "node:test";
import { dispatchScenarioDefaults } from "./scenario-defaults.ts";

const f = (v: number) => ({ t: "float", v });

function call(params: Record<string, unknown>) {
  return dispatchScenarioDefaults({
    space_id: "global_legacy", method: "defaults", params,
  }) as Record<string, any>;
}

const base = {
  completed: 4, failed: 1, cycle_sample: 3,
  cycle_p50: f(48), cycle_p90: f(67.2),
  total_known_part: f(17),
  daily_cost_parts: [1, 1, 1, 1, 1, 1, 1, 10].map(f),
};

test("derived defaults from ledger facts", () => {
  const out = call(base);
  assert.equal(out.error, null);
  assert.equal(out.defaults.unit_cost, "4.25");
  assert.equal(out.defaults.lead_days, "2");
  assert.equal(out.defaults.defect_rate, "0.2");
  assert.notEqual(out.defaults.volatility, null);
  assert.equal(out.unit_cost_basis, true);
  assert.equal(out.volatility_status, "derived");
});

test("insufficient basis is honest None", () => {
  const out = call({
    completed: 0, failed: 0, cycle_sample: 0,
    cycle_p50: { t: "none" }, cycle_p90: { t: "none" },
    total_known_part: f(0), daily_cost_parts: [],
  });
  assert.equal(out.defaults.unit_cost, null);
  assert.equal(out.defaults.lead_days, null);
  assert.equal(out.defaults.defect_rate, null);
  assert.equal(out.defaults.volatility, null);
  assert.equal(out.volatility_status, "insufficient_days");
});

test("space mismatch refused", () => {
  assert.throws(
    () => dispatchScenarioDefaults({
      space_id: "global_legacy", method: "defaults",
      params: { ...base, space_id: "other" },
    }),
    /space/);
});
