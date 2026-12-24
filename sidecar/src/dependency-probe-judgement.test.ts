import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchDependencyProbe,
} from "./dependency-probe-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchDependencyProbe({
    space_id: "global_legacy", method: "dependency_probe", params,
  });
}

test("probe present and missing", () => {
  assert.deepEqual(
    call({ phase: "probe", spec_is_none: false,
           is_swallowed_error: false, error_source: null }),
    { action: "present" });
  assert.deepEqual(
    call({ phase: "probe", spec_is_none: true,
           is_swallowed_error: false, error_source: null }),
    { action: "missing" });
});

test("swallowed errors count as missing, others raise", () => {
  assert.deepEqual(
    call({ phase: "probe", spec_is_none: false,
           is_swallowed_error: true, error_source: "probe" }),
    { action: "missing" });
  assert.deepEqual(
    call({ phase: "probe", spec_is_none: false,
           is_swallowed_error: false, error_source: "probe" }),
    { action: "raise", source: "probe" });
});

test("health healthy and degraded", () => {
  assert.deepEqual(
    call({ phase: "health_missing", missing_truthy: false,
           error_source: null }),
    { action: "healthy" });
  assert.deepEqual(
    call({ phase: "health_missing", missing_truthy: true,
           error_source: null }),
    { action: "degraded" });
  assert.deepEqual(
    call({ phase: "health_missing", missing_truthy: false,
           error_source: "missing_probe" }),
    { action: "raise", source: "missing_probe" });
  assert.deepEqual(
    call({ phase: "health_names", error_source: null }),
    { action: "continue" });
  assert.deepEqual(
    call({ phase: "health_names", error_source: "names_probe" }),
    { action: "raise", source: "names_probe" });
});

test("blocking any short-circuit", () => {
  assert.deepEqual(
    call({ phase: "health_blocking", index: 0,
           blocking_truthy: true, is_last: false,
           error_source: null }),
    { action: "blocks" });
  assert.deepEqual(
    call({ phase: "health_blocking", index: 0,
           blocking_truthy: false, is_last: false,
           error_source: null }),
    { action: "continue" });
  assert.deepEqual(
    call({ phase: "health_blocking", index: 2,
           blocking_truthy: false, is_last: true,
           error_source: null }),
    { action: "no_block" });
  assert.deepEqual(
    call({ phase: "health_blocking", index: 1,
           blocking_truthy: false, is_last: false,
           error_source: "blocking_probe" }),
    { action: "raise", source: "blocking_probe" });
});
