import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchSeriesForecast,
  ForecastCoreError,
} from "./series-forecast.ts";

function num(v: number) {
  return { t: "number", v };
}

function forecast(values: unknown[], steps: unknown = { t: "int", v: 1 }) {
  return dispatchSeriesForecast({
    space_id: "global_legacy",
    method: "forecast",
    params: { steps, values_kind: "sequence", values },
  }) as {
    projected: number[];
    historical_avg: number;
    trend: string;
    confidence: number;
    basis_points: number;
    slope: number;
  };
}

test("empty and single sample keep the zero-confidence contract", () => {
  const empty = forecast([], { t: "int", v: 3 });
  assert.deepEqual(empty.projected, [0, 0, 0]);
  assert.equal(empty.confidence, 0);
  assert.equal(empty.trend, "stable");
  assert.equal(empty.basis_points, 0);
  const single = forecast([num(5)], { t: "int", v: 2 });
  assert.deepEqual(single.projected, [5, 5]);
  assert.equal(single.historical_avg, 5);
  const negative = forecast([num(-5)], { t: "int", v: 2 });
  assert.deepEqual(negative.projected, [0, 0]);
  assert.equal(negative.historical_avg, -5);
});

test("exact linear series projects the fitted line", () => {
  const out = forecast([num(10), num(20), num(30), num(40)], {
    t: "int",
    v: 2,
  });
  assert.deepEqual(out.projected, [50, 60]);
  assert.equal(out.trend, "increasing");
  assert.equal(out.slope, 10);
  assert.equal(out.confidence, 0.4);
});

test("decreasing projection clamps at zero", () => {
  const out = forecast([num(40), num(30), num(20), num(10)], {
    t: "int",
    v: 3,
  });
  assert.equal(out.trend, "decreasing");
  assert.deepEqual(out.projected, [0, 0, 0]);
});

test("flat series is stable with no fabricated variation", () => {
  const out = forecast(
    Array.from({ length: 10 }, () => num(10)),
    { t: "int", v: 7 },
  );
  assert.equal(out.trend, "stable");
  assert.deepEqual(out.projected, [10, 10, 10, 10, 10, 10, 10]);
  assert.equal(out.confidence, 1);
});

test("trend boundary: slope at exactly 1% of mean is stable", () => {
  const vals = [95.5, 96.5, 97.5, 98.5, 99.5, 100.5, 101.5, 102.5, 103.5, 104.5];
  assert.equal(forecast(vals.map(num)).trend, "stable");
  const beyond = vals.map((v, i) => v + i * 0.01);
  assert.equal(forecast(beyond.map(num)).trend, "increasing");
});

test("invalid samples refuse with exact Python texts", () => {
  const bad: Array<[unknown, string]> = [
    [{ t: "nonfinite", repr: "nan" }, "样本不是有限数：nan"],
    [{ t: "nonfinite", repr: "inf" }, "样本不是有限数：inf"],
    [{ t: "str" }, "样本不是数值：str"],
    [{ t: "bool" }, "样本不是数值：bool"],
    [{ t: "none" }, "样本不是数值：NoneType"],
    [{ t: "list" }, "样本不是数值：list"],
    [{ t: "dict" }, "样本不是数值：dict"],
    [{ t: "overflow" }, "样本超出 float 范围"],
    [{ t: "bigint", text: "1" + "0".repeat(400) }, "样本超出 float 范围"],
  ];
  for (const [fact, message] of bad) {
    assert.throws(
      () => forecast([fact]),
      (err: unknown) =>
        err instanceof ForecastCoreError &&
        err.reason === "forecast_invalid" &&
        err.message === message,
    );
  }
});

test("non-sequence values refuse with the Python type name", () => {
  for (const [kind, typeName] of [
    ["none", "NoneType"],
    ["str", "str"],
    ["bytes", "bytes"],
    ["dict", "dict"],
  ] as const) {
    assert.throws(
      () =>
        dispatchSeriesForecast({
          space_id: "global_legacy",
          method: "forecast",
          params: { steps: { t: "int", v: 1 }, values_kind: kind },
        }),
      (err: unknown) =>
        err instanceof ForecastCoreError &&
        err.message === `样本不是数值序列：${typeName}`,
    );
  }
});

test("invalid steps refuse before sample judgement", () => {
  for (const [fact, message] of [
    [{ t: "int", v: 0 }, "预测步数须正整数：0"],
    [{ t: "int", v: -1 }, "预测步数须正整数：-1"],
    [{ t: "bool", repr: "True" }, "预测步数须正整数：True"],
    [{ t: "other", repr: "1.5" }, "预测步数须正整数：1.5"],
    [{ t: "other", repr: "'3'" }, "预测步数须正整数：'3'"],
  ] as const) {
    assert.throws(
      () => forecast([{ t: "str" }], fact),
      (err: unknown) =>
        err instanceof ForecastCoreError && err.message === message,
    );
  }
});

test("space guard refuses cross-space payload claims", () => {
  assert.throws(
    () =>
      dispatchSeriesForecast({
        space_id: "global_legacy",
        method: "forecast",
        params: {
          steps: { t: "int", v: 1 },
          values_kind: "sequence",
          values: [],
          forecast_space_id: "space-other",
        },
      }),
    (err: unknown) =>
      err instanceof ForecastCoreError && err.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchSeriesForecast({
        space_id: "",
        method: "forecast",
        params: {},
      }),
    (err: unknown) =>
      err instanceof ForecastCoreError && err.reason === "space_missing",
  );
});

test("unknown method refuses", () => {
  assert.throws(
    () =>
      dispatchSeriesForecast({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    (err: unknown) =>
      err instanceof ForecastCoreError && err.reason === "unknown_method",
  );
});
