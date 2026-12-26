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
    known_rows: 14,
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

test("single baseline spike does not mask last-day spike (LOO)", () => {
  const out = scan({
    min_days: 7,
    threshold: 2.0,
    known_rows: 30,
    unknown_rows: 0,
    bots: [
      {
        index: 0,
        series: [...Array(28).fill(1), 100, 20],
      },
    ],
  });
  assert.deepEqual(out.anomalies, [0]);
  const bot = (out.bots as Record<string, unknown>[])[0];
  assert.equal(bot.tier, "anomaly");
  assert.equal(bot.judgement_basis, "leave_one_out_baseline_outlier");
});

test("LOO never cherry-picks a non-outlier baseline day", () => {
  const out = scan({
    min_days: 7,
    threshold: 2.0,
    known_rows: 20,
    unknown_rows: 0,
    bots: [
      {
        index: 0,
        series: [
          4.6, 7.0, 4.3, 8.9, 8.0, 7.6, 1.8, 7.0, 2.0, 2.5,
          8.6, 4.3, 7.6, 5.2, 3.8, 8.6, 6.5, 6.2, 6.8, 10.9,
        ],
      },
    ],
  });
  assert.deepEqual(out.anomalies, []);
  assert.equal(
    (out.bots as Record<string, unknown>[])[0].judgement_basis,
    "full_series",
  );
});

test("negative series, vacuous min_days, inconsistent rows refuse", () => {
  assert.throws(
    () =>
      scan({
        ...base,
        bots: [{ index: 0, series: [1, 1, 1, 1, 1, -50, 40] }],
      }),
    /negative/,
  );
  assert.throws(
    () => scan({ ...base, min_days: 1, bots: [] }),
    /at least 2/,
  );
  assert.throws(
    () =>
      scan({
        ...base,
        known_rows: 0,
        bots: [{ index: 0, series: [1, 1, 1, 1, 1, 1, 40] }],
      }),
    /known_rows/,
  );
});

test("absolute floor: micro spike normal, above floor anomaly", () => {
  const micro = scan({
    ...base, known_rows: 7, absolute_floor: 1.0,
    bots: [{ index: 0, series: [0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.5] }],
  });
  assert.deepEqual(micro.anomalies, []);
  const big = scan({
    ...base, known_rows: 7, absolute_floor: 1.0,
    bots: [{ index: 0, series: [0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 5] }],
  });
  assert.deepEqual(big.anomalies, [0]);
  assert.throws(
    () => scan({ ...base, absolute_floor: -1, bots: [] }),
    /absolute_floor/,
  );
});

test("zero-filled days satisfy series-day consistency", () => {
  const out = scan({
    ...base, known_rows: 2, zero_filled_days: 5,
    bots: [{ index: 0, series: [1, 0, 0, 0, 0, 0, 40] }],
  });
  assert.deepEqual(out.anomalies, [0]);
});
