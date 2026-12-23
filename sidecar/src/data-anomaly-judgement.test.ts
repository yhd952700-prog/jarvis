import assert from "node:assert/strict";
import test from "node:test";

import {
  DataAnomalyCoreError,
  dispatchDataAnomaly,
} from "./data-anomaly-judgement.ts";

// Facts mirror the Python adapter: probe outcomes,
// op classes and numeric facts only. Space and
// metric text never cross IPC.
function call(params: Record<string, unknown>) {
  return dispatchDataAnomaly({
    space_id: "sp1",
    method: "evaluate",
    params,
  });
}

test("space and shape gates refuse in legacy order", () => {
  assert.deepEqual(
    call({ phase: "space", space_kind: "blank", error_source: null }),
    { action: "refuse_space" },
  );
  assert.deepEqual(
    call({ phase: "space", space_kind: "ok", error_source: "p" }),
    { action: "raise", source: "p" },
  );
  assert.deepEqual(
    call({ phase: "rules_shape", is_list: false, length: null, error_source: null }),
    { action: "refuse_rules" },
  );
  assert.deepEqual(
    call({ phase: "rules_shape", is_list: true, length: 101, error_source: null }),
    { action: "refuse_rules" },
  );
  assert.deepEqual(
    call({ phase: "rules_shape", is_list: true, length: 100, error_source: null }),
    { action: "proceed" },
  );
  assert.deepEqual(
    call({ phase: "series_shape", is_dict: false, error_source: null }),
    { action: "refuse_series" },
  );
  assert.deepEqual(
    call({ phase: "stamp", now_is_none: true, error_source: null }),
    { action: "use_clock" },
  );
  assert.deepEqual(
    call({ phase: "stamp", now_is_none: false, error_source: null }),
    { action: "use_value" },
  );
});

test("rule gates own op whitelist and numeric rules", () => {
  assert.deepEqual(
    call({ phase: "rule_dict", is_dict: false, error_source: null }),
    { action: "refuse_rule_dict" },
  );
  assert.deepEqual(
    call({ phase: "rule_metric_op", metric_empty: true, op_class: "gt", error_source: null }),
    { action: "refuse_metric_op" },
  );
  assert.deepEqual(
    call({ phase: "rule_metric_op", metric_empty: false, op_class: "other", error_source: null }),
    { action: "refuse_metric_op" },
  );
  assert.deepEqual(
    call({ phase: "rule_metric_op", metric_empty: false, op_class: "zscore", error_source: null }),
    { action: "proceed" },
  );
  const numbers = (facts: Record<string, unknown>) =>
    call({ phase: "rule_numbers", error_source: null, caught: false, ...facts });
  assert.deepEqual(
    numbers({ error_source: "n", caught: true, threshold: null, cooldown: null }),
    { action: "refuse_numbers" },
  );
  assert.deepEqual(
    numbers({ error_source: "n", caught: false, threshold: null, cooldown: null }),
    { action: "raise", source: "n" },
  );
  assert.deepEqual(numbers({ threshold: "inf", cooldown: "0.0" }),
    { action: "refuse_threshold" });
  assert.deepEqual(numbers({ threshold: "1.0", cooldown: "-1.0" }),
    { action: "refuse_threshold" });
  // Legacy quirk: a NaN cooldown is not < 0, so it passes.
  assert.deepEqual(numbers({ threshold: "1.0", cooldown: "nan" }),
    { action: "proceed" });
});

test("points filtering and threshold firing", () => {
  const shape = (facts: Record<string, unknown>) =>
    call({ phase: "points_shape", error_source: null, ...facts });
  assert.deepEqual(shape({ raw_kind: "none", length: null }),
    { action: "empty" });
  assert.deepEqual(shape({ raw_kind: "invalid", length: null }),
    { action: "refuse_points" });
  assert.deepEqual(shape({ raw_kind: "seq", length: 10001 }),
    { action: "refuse_points" });
  assert.deepEqual(shape({ raw_kind: "seq", length: 10000 }),
    { action: "iterate" });
  const fires = (points: unknown[], op = "gt", threshold = "1.0") =>
    call({
      phase: "points_fires", error_source: null, points,
      op_class: op, threshold,
    });
  const num = (first: string, second: string | null = first) =>
    ({ kind: "num", first, second });
  assert.deepEqual(fires([]),
    { action: "fired_check", hit: false, value: null });
  // Non-finite first readings are dropped; latest finite decides.
  assert.deepEqual(fires([num("nan", null), num("5.0"), num("inf", null)]),
    { action: "fired_check", hit: true, value: "5" });
  assert.deepEqual(fires([num("1.0")], "ge"),
    { action: "fired_check", hit: true, value: "1" });
  assert.deepEqual(fires([num("-0.0")], "lt", "0.0"),
    { action: "fired_check", hit: false, value: "-0.0" });
  assert.deepEqual(fires([{ kind: "bad" }]),
    { action: "refuse_point_value" });
});

test("zscore firing keeps legacy arithmetic", () => {
  const num = (v: string) => ({ kind: "num", first: v, second: v });
  const fires = (points: unknown[], threshold: string) =>
    call({
      phase: "points_fires", error_source: null, points,
      op_class: "zscore", threshold,
    });
  assert.deepEqual(fires([num("1.0"), num("100.0")], "0.1"),
    { action: "fired_check", hit: false, value: "100" });
  assert.deepEqual(fires([num("1.0"), num("1.0"), num("1.0")], "0.1"),
    { action: "fired_check", hit: false, value: "1" });
  assert.deepEqual(
    fires([num("1.0"), num("1.0"), num("1.0"), num("10.0")], "1.0"),
    { action: "fired_check", hit: true, value: "10" });
  // Finite base squaring past the double range:
  // Python ** raises OverflowError, JS gives Infinity.
  assert.deepEqual(
    fires([num("1e308"), num("-1e308"), num("0.0")], "0.1"),
    { action: "raise_overflow" });
  // Sum overflow: mean inf, z NaN, never fires.
  assert.deepEqual(
    fires([num("1e308"), num("1e308"), num("1e308")], "0.1"),
    { action: "fired_check", hit: false, value: "1e+308" });
});

test("cooldown selection", () => {
  const gate = (facts: Record<string, unknown>) =>
    call({ phase: "cooldown_gate", error_source: null, ...facts });
  assert.deepEqual(
    gate({ cooldown: "0.0", previous_kind: "numeric" }),
    { action: "fire" });
  assert.deepEqual(
    gate({ cooldown: "nan", previous_kind: "numeric" }),
    { action: "fire" });
  assert.deepEqual(
    gate({ cooldown: "10.0", previous_kind: "other" }),
    { action: "fire" });
  assert.deepEqual(
    gate({ cooldown: "10.0", previous_kind: "numeric" }),
    { action: "need_previous" });
  const decide = (stamp: string, previous: string, cooldown: string) =>
    call({
      phase: "cooldown_decide", error_source: null,
      stamp, previous, cooldown,
    });
  assert.deepEqual(decide("105.0", "100.0", "10.0"),
    { action: "suppressed" });
  assert.deepEqual(decide("110.0", "100.0", "10.0"),
    { action: "fire" });
  assert.deepEqual(decide("nan", "100.0", "10.0"),
    { action: "fire" });
});

test("space envelope guard", () => {
  assert.throws(
    () => dispatchDataAnomaly({
      space_id: "sp1", method: "evaluate",
      params: { phase: "space", space_kind: "ok", error_source: null, space_id: "sp2" },
    }),
    DataAnomalyCoreError,
  );
  assert.throws(
    () => dispatchDataAnomaly({
      space_id: "sp1", method: "nope", params: {},
    }),
    DataAnomalyCoreError,
  );
});
