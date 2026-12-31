import assert from "node:assert/strict";
import test from "node:test";

import {
  DescriptiveStatsCoreError,
  dispatchDescriptiveStats,
} from "./descriptive-stats.ts";

function num(v: number) {
  return { t: "number", v, repr: String(v) };
}

function call(method: string, params: Record<string, unknown>) {
  return dispatchDescriptiveStats({
    space_id: "global_legacy",
    method,
    params,
  });
}

function summary(values: unknown[]) {
  return call("summary", { values_kind: "sequence", values }) as Record<
    string,
    number
  >;
}

test("empty and single sample keep the zero contract", () => {
  assert.deepEqual(summary([]), {
    count: 0, mean: 0, median: 0, std: 0, min: 0, max: 0, sum: 0,
  });
  const single = summary([num(7)]);
  assert.equal(single.count, 1);
  assert.equal(single.mean, 7);
  assert.equal(single.median, 7);
  assert.equal(single.std, 0);
  assert.deepEqual(
    call("mean_std", { values_kind: "sequence", values: [] }),
    { mean: 0, std: 0 },
  );
});

test("summary judges mean median sample std min max sum", () => {
  const out = summary([2, 4, 4, 4, 5, 5, 7, 9].map(num));
  assert.equal(out.count, 8);
  assert.equal(out.mean, 5);
  assert.equal(out.median, 4.5);
  assert.ok(Math.abs(out.std - 2.138089935299395) < 1e-12);
  assert.equal(out.min, 2);
  assert.equal(out.max, 9);
  assert.equal(out.sum, 40);
});

test("mean_std pair uses sample std", () => {
  assert.deepEqual(
    call("mean_std", {
      values_kind: "sequence",
      values: [num(2), num(4), num(6)],
    }),
    { mean: 4, std: 2 },
  );
});

test("outliers judge z-score indices, zero std yields none", () => {
  const values = [1, 1, 1, 1, 1, 1, 1, 100].map(num);
  assert.deepEqual(
    call("outliers", {
      threshold: num(2), values_kind: "sequence", values,
    }),
    { indices: [7] },
  );
  assert.deepEqual(
    call("outliers", {
      threshold: num(2),
      values_kind: "sequence",
      values: [num(3), num(3), num(3)],
    }),
    { indices: [] },
  );
  assert.deepEqual(
    call("outliers", {
      threshold: num(0),
      values_kind: "sequence",
      values: [num(1), num(2), num(3)],
    }),
    { indices: [0, 2] },
  );
});

test("huge finite samples scale without overflow, sum refuses", () => {
  const pair = call("mean_std", {
    values_kind: "sequence",
    values: [num(1e308), num(1e308)],
  }) as { mean: number; std: number };
  assert.equal(pair.mean, 1e308);
  assert.equal(pair.std, 0);
  assert.throws(
    () => summary([num(1e308), num(1e308)]),
    (error: unknown) =>
      error instanceof DescriptiveStatsCoreError &&
      error.reason === "stats_invalid" &&
      error.message === "sum结果溢出：非有限",
  );
});

test("invalid samples fail closed with exact texts", () => {
  const cases: Array<[unknown, string]> = [
    [{ t: "bool" }, "样本不是数值：bool"],
    [{ t: "str" }, "样本不是数值：str"],
    [{ t: "none" }, "样本不是数值：NoneType"],
    [{ t: "nonfinite", repr: "nan" }, "样本不是有限数：nan"],
    [{ t: "overflow" }, "样本超出 float 范围"],
    [{ t: "other", type: "Decimal" }, "样本不是数值：Decimal"],
  ];
  for (const [fact, message] of cases) {
    assert.throws(
      () => summary([fact]),
      (error: unknown) =>
        error instanceof DescriptiveStatsCoreError &&
        error.message === message,
    );
  }
  assert.throws(
    () => call("summary", { values_kind: "dict" }),
    /样本不是数值序列：dict/,
  );
});

test("threshold judged before samples, empty set does not mask it", () => {
  assert.throws(
    () =>
      call("outliers", {
        threshold: { t: "number", v: -0.5, repr: "-0.5" },
        values_kind: "sequence",
        values: [],
      }),
    /阈值不能为负：-0\.5/,
  );
  assert.throws(
    () =>
      call("outliers", {
        threshold: { t: "nonfinite", repr: "inf" },
        values_kind: "sequence",
        values: [],
      }),
    /阈值不是有限数：inf/,
  );
  assert.throws(
    () =>
      call("outliers", {
        threshold: { t: "str" },
        values_kind: "sequence",
        values: [],
      }),
    /阈值不是数值：str/,
  );
});

test("space guard refuses cross-space payload claim", () => {
  assert.throws(
    () =>
      call("summary", {
        values_kind: "sequence",
        values: [],
        stats_space_id: "other-space",
      }),
    (error: unknown) =>
      error instanceof DescriptiveStatsCoreError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchDescriptiveStats({
        space_id: "",
        method: "summary",
        params: { values_kind: "sequence", values: [] },
      }),
    (error: unknown) =>
      error instanceof DescriptiveStatsCoreError &&
      error.reason === "space_missing",
  );
});

test("unknown method refused", () => {
  assert.throws(
    () => call("bogus", { values_kind: "sequence", values: [] }),
    /unknown descriptive stats method: bogus/,
  );
});
