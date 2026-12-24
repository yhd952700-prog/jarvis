import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchSystemMetrics,
} from "./system-metrics-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchSystemMetrics({
    space_id: "global_legacy", method: "system_metrics", params,
  });
}

test("interval gate", () => {
  assert.deepEqual(
    call({ phase: "interval", is_none: true, is_bool: false,
           is_number: false, value_text: null,
           error_source: null }),
    { action: "none" });
  assert.deepEqual(
    call({ phase: "interval", is_none: false, is_bool: true,
           is_number: false, value_text: null,
           error_source: null }),
    { action: "raise_interval_type" });
  assert.deepEqual(
    call({ phase: "interval", is_none: false, is_bool: false,
           is_number: true, value_text: "60.0",
           error_source: null }),
    { action: "ok" });
  assert.deepEqual(
    call({ phase: "interval", is_none: false, is_bool: false,
           is_number: true, value_text: "60.00000000000001",
           error_source: null }),
    { action: "raise_interval_range" });
  assert.deepEqual(
    call({ phase: "interval", is_none: false, is_bool: false,
           is_number: true, value_text: "nan",
           error_source: null }),
    { action: "raise_interval_range" });
  assert.deepEqual(
    call({ phase: "interval", is_none: false, is_bool: false,
           is_number: true, value_text: null,
           error_source: "float_probe" }),
    { action: "raise", source: "float_probe" });
});

test("pid, percent and rss gates", () => {
  assert.deepEqual(
    call({ phase: "pid", is_none: false, is_bool: false,
           index_failed: false, value_text: "7",
           error_source: null }),
    { action: "ok" });
  assert.deepEqual(
    call({ phase: "pid", is_none: false, is_bool: false,
           index_failed: true, value_text: null,
           error_source: null }),
    { action: "raise_pid_type" });
  assert.deepEqual(
    call({ phase: "pid", is_none: false, is_bool: false,
           index_failed: false, value_text: "0",
           error_source: null }),
    { action: "raise_pid_positive" });
  assert.deepEqual(
    call({ phase: "percent", is_bool: false, is_number: true,
           value_text: "250.0", error_source: null }),
    { action: "ok", clamped: true });
  assert.deepEqual(
    call({ phase: "percent", is_bool: false, is_number: true,
           value_text: "-0.0", error_source: null }),
    { action: "ok", clamped: false });
  assert.deepEqual(
    call({ phase: "percent", is_bool: false, is_number: false,
           value_text: null, error_source: null }),
    { action: "raise_not_numeric" });
  assert.deepEqual(
    call({ phase: "rss", is_bool: false, index_failed: false,
           value_text: "-1", error_source: null }),
    { action: "raise_rss_negative" });
  assert.deepEqual(
    call({ phase: "rss", is_bool: true, index_failed: false,
           value_text: null, error_source: null }),
    { action: "raise_rss_invalid" });
});

test("rss/total percent and sample unification", () => {
  assert.deepEqual(
    call({ phase: "rss_total", rss_is_bool: false,
           total_is_bool: false, index_failed: false,
           rss_text: "250", total_text: "1000",
           error_source: null }),
    { action: "ok", value_text: "25" });
  assert.deepEqual(
    call({ phase: "rss_total", rss_is_bool: false,
           total_is_bool: false, index_failed: false,
           rss_text: "1", total_text: "3",
           error_source: null }),
    { action: "ok", value_text: "33.33333333333333" });
  assert.deepEqual(
    call({ phase: "rss_total", rss_is_bool: false,
           total_is_bool: false, index_failed: false,
           rss_text: "2000", total_text: "1000",
           error_source: null }),
    { action: "ok", value_text: "100.0" });
  assert.deepEqual(
    call({ phase: "rss_total", rss_is_bool: false,
           total_is_bool: false, index_failed: false,
           rss_text: "0", total_text: "0",
           error_source: null }),
    { action: "raise_pair_sign" });
  assert.deepEqual(
    call({ phase: "sample", label: "cpu_percent",
           error_source: "sample_probe" }),
    { action: "raise_sample", source: "sample_probe",
      label: "cpu_percent" });
  assert.deepEqual(
    call({ phase: "sample", label: "rss", error_source: null }),
    { action: "continue" });
});

test("space guard and unknown phase fail closed", () => {
  assert.throws(
    () => dispatchSystemMetrics({
      space_id: "global_legacy", method: "system_metrics",
      params: { phase: "interval", space_id: "space-b" },
    }), /does not match/);
  assert.throws(
    () => dispatchSystemMetrics({
      space_id: "global_legacy", method: "system_metrics",
      params: { phase: "interval",
                system_metrics_space_id: "space-b" },
    }), /does not match/);
  assert.throws(
    () => call({ phase: "nope" }),
    /unknown system_metrics phase/);
  assert.throws(
    () => dispatchSystemMetrics({
      space_id: "", method: "system_metrics",
      params: { phase: "interval" },
    }), /space_id is required/);
});
