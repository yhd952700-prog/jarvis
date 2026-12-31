import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchWindowing,
} from "./windowing-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchWindowing({
    space_id: "global_legacy", method: "windowing", params,
  });
}

test("size and step positive-integer gates", () => {
  assert.deepEqual(
    call({ phase: "size", kind: "int", lt_one: false }),
    { action: "continue" });
  assert.deepEqual(
    call({ phase: "size", kind: "int", lt_one: true }),
    { action: "raise_size" });
  assert.deepEqual(
    call({ phase: "size", kind: "bool", lt_one: null }),
    { action: "raise_size" });
  assert.deepEqual(
    call({ phase: "step", kind: "other", lt_one: null }),
    { action: "raise_step" });
  assert.deepEqual(
    call({ phase: "step", kind: "int", lt_one: null,
           error_source: "step_probe" }),
    { action: "raise", source: "step_probe" });
});

test("items kind and iterability gates", () => {
  assert.deepEqual(
    call({ phase: "items", kind: "other" }),
    { action: "continue" });
  for (const kind of ["none", "bytes", "bytearray", "dict"]) {
    assert.deepEqual(
      call({ phase: "items", kind }),
      { action: "raise_items" });
  }
  assert.deepEqual(
    call({ phase: "iter", outcome: "ok" }),
    { action: "continue" });
  assert.deepEqual(
    call({ phase: "iter", outcome: "type_error" }),
    { action: "raise_not_iterable" });
  assert.deepEqual(
    call({ phase: "iter", outcome: "error",
           error_source: "iter_probe" }),
    { action: "raise", source: "iter_probe" });
});

test("complete-window plan", () => {
  assert.deepEqual(
    call({ phase: "plan", size: "3", step: "2" }),
    { action: "plan", size: "3", step: "2",
      complete_only: true });
  assert.deepEqual(
    call({ phase: "plan", size: "0", step: "1" }),
    { action: "plan", size: "0", step: "1",
      complete_only: true });
  assert.throws(
    () => call({ phase: "plan", size: "x", step: "1" }),
    /not an integer/);
});

test("space guard and unknown phase fail closed", () => {
  assert.throws(
    () => dispatchWindowing({
      space_id: "global_legacy", method: "windowing",
      params: { phase: "size", space_id: "space-b" },
    }), /does not match/);
  assert.throws(
    () => call({ phase: "nope" }),
    /unknown sliding window phase/);
  assert.throws(
    () => call({ phase: "size", kind: "int", lt_one: "yes" }),
    /not boolean/);
});
