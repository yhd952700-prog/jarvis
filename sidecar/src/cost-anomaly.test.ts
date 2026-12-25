import assert from "node:assert/strict";
import test from "node:test";

import { dispatchCostAnomaly } from "./cost-anomaly.ts";

function scan(params: Record<string, unknown>) {
  return dispatchCostAnomaly({
    space_id: "global_legacy",
    method: "scan",
    params,
  });
}

const base = { min_days: 5, threshold: 2.0, known_rows: 7, unknown_rows: 0 };

test("last-day spike above median is anomaly, scan degraded", () => {
  const out = scan({
    ...base,
    unknown_rows: 1,
    bots: [
      { index: 0, series: [1, 1.1, 0.9, 1, 1.05, 1, 40] },
      { index: 1, series: [2, 2.1, 1.9, 2, 2.05, 2, 2.1] },
    ],
  });
  assert.equal(out.tier, "degraded");
  assert.deepEqual(out.anomalies, [0]);
  const bots = out.bots as Record<string, unknown>[];
  assert.equal(bots[0].tier, "anomaly");
  assert.equal(bots[0].median_daily_cost, 1);
  assert.equal(bots[1].tier, "normal");
});

test("insufficient data and all-unknown tiers are honest", () => {
  const short = scan({
    ...base,
    known_rows: 2,
    bots: [{ index: 0, series: [1, 50] }],
  });
  assert.equal(short.tier, "degraded");
  assert.deepEqual(short.anomalies, []);
  assert.equal(
    (short.bots as Record<string, unknown>[])[0].tier,
    "insufficient_data",
  );
  const unknown = scan({
    ...base,
    known_rows: 0,
    unknown_rows: 3,
    bots: [],
  });
  assert.equal(unknown.tier, "not_configured");
});

test("ready when no spike, no unknown, all sufficient", () => {
  const out = scan({
    ...base,
    bots: [{ index: 0, series: [1, 1.1, 0.9, 1, 1.05, 1, 1.02] }],
  });
  assert.equal(out.tier, "ready");
  assert.deepEqual(out.anomalies, []);
});

test("truncated input window never reads ready", () => {
  const out = scan({
    ...base,
    rows_truncated: true,
    bots: [{ index: 0, series: [1, 1.1, 0.9, 1, 1.05, 1, 1.02] }],
  });
  assert.equal(out.tier, "degraded");
  assert.deepEqual(out.anomalies, []);
});

test("last-day drop is not a spike", () => {
  const out = scan({
    ...base,
    bots: [{ index: 0, series: [40, 41, 39, 40, 40.5, 40, 1] }],
  });
  assert.deepEqual(out.anomalies, []);
  assert.equal((out.bots as Record<string, unknown>[])[0].tier, "normal");
});

test("space mismatch and invalid facts fail closed", () => {
  assert.throws(
    () =>
      scan({
        ...base,
        cost_anomaly_space_id: "space-other",
        bots: [],
      }),
    /space/,
  );
  assert.throws(
    () => scan({ ...base, bots: [{ index: 0, series: [1, Number.NaN] }] }),
    /finite/,
  );
  assert.throws(
    () =>
      scan({
        ...base,
        bots: [
          { index: 0, series: [1, 2, 3, 4, 5] },
          { index: 0, series: [1, 2, 3, 4, 5] },
        ],
      }),
    /unique/,
  );
  assert.throws(
    () => scan({ ...base, threshold: -1, bots: [{ index: 0, series: [1, 2, 3, 4, 5] }] }),
    /阈值不能为负/,
  );
});
