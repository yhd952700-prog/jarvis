import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchSqliteNoMmap,
} from "./sqlite-no-mmap-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchSqliteNoMmap({
    space_id: "global_legacy", method: "sqlite_no_mmap", params,
  });
}

test("journal readback normalisation", () => {
  assert.deepEqual(
    call({ phase: "journal_probe", is_sqlite_error: false,
           error_source: null }),
    { action: "continue" });
  assert.deepEqual(
    call({ phase: "journal_probe", is_sqlite_error: true,
           error_source: "probe" }),
    { action: "empty" });
  assert.deepEqual(
    call({ phase: "journal_probe", is_sqlite_error: false,
           error_source: "probe" }),
    { action: "raise", source: "probe" });
  assert.deepEqual(
    call({ phase: "journal_row", row_truthy: true,
           error_source: null }),
    { action: "value" });
  assert.deepEqual(
    call({ phase: "journal_row", row_truthy: false,
           error_source: null }),
    { action: "empty" });
  assert.deepEqual(
    call({ phase: "journal_row", row_truthy: false,
           error_source: "bool_probe" }),
    { action: "raise", source: "bool_probe" });
});

test("delete/memory acceptance", () => {
  assert.deepEqual(
    call({ phase: "initial", eq_delete: true,
           eq_memory: false, error_source: null }),
    { action: "continue" });
  assert.deepEqual(
    call({ phase: "initial", eq_delete: false,
           eq_memory: true, error_source: null }),
    { action: "continue" });
  assert.deepEqual(
    call({ phase: "initial", eq_delete: false,
           eq_memory: false, error_source: null }),
    { action: "switch" });
  assert.deepEqual(
    call({ phase: "initial", eq_delete: false,
           eq_memory: false, error_source: "probe" }),
    { action: "raise", source: "probe" });
});

test("bounded switch retry", () => {
  assert.deepEqual(
    call({ phase: "switch_attempt", attempt: 0,
           is_operational: false, error_source: null }),
    { action: "done" });
  assert.deepEqual(
    call({ phase: "switch_attempt", attempt: 0,
           is_operational: true, error_source: "probe" }),
    { action: "retry", delay_ms: 100 });
  assert.deepEqual(
    call({ phase: "switch_attempt", attempt: 18,
           is_operational: true, error_source: "probe" }),
    { action: "retry", delay_ms: 100 });
  assert.deepEqual(
    call({ phase: "switch_attempt", attempt: 19,
           is_operational: true, error_source: "probe" }),
    { action: "exhausted", source: "probe", delay_ms: 100 });
  assert.deepEqual(
    call({ phase: "switch_attempt", attempt: 0,
           is_operational: false, error_source: "probe" }),
    { action: "raise", source: "probe" });
});

test("final gate, pragma order, connect close gate", () => {
  assert.deepEqual(
    call({ phase: "final", eq_delete: true,
           eq_memory: false, error_source: null }),
    { action: "pragmas",
      pragmas: ["mmap_size", "synchronous", "busy_timeout"] });
  assert.deepEqual(
    call({ phase: "final", eq_delete: false,
           eq_memory: false, error_source: null }),
    { action: "raise_runtime" });
  assert.deepEqual(
    call({ phase: "connect", error_source: null }),
    { action: "continue" });
  assert.deepEqual(
    call({ phase: "connect", error_source: "probe" }),
    { action: "raise", source: "probe" });
  assert.deepEqual(
    call({ phase: "apply_outcome", is_exception: false,
           error_source: null }),
    { action: "return" });
  assert.deepEqual(
    call({ phase: "apply_outcome", is_exception: true,
           error_source: "probe" }),
    { action: "close_raise", source: "probe" });
  assert.deepEqual(
    call({ phase: "apply_outcome", is_exception: false,
           error_source: "probe" }),
    { action: "raise", source: "probe" });
});
