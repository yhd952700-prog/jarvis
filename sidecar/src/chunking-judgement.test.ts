import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchChunking,
} from "./chunking-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchChunking({
    space_id: "global_legacy", method: "chunking", params,
  });
}

test("size positive-integer gate", () => {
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
    call({ phase: "size", kind: "other", lt_one: null }),
    { action: "raise_size" });
  assert.deepEqual(
    call({ phase: "size", kind: "int", lt_one: null,
           error_source: "size_probe" }),
    { action: "raise", source: "size_probe" });
});

test("items kind and iterability gates", () => {
  assert.deepEqual(
    call({ phase: "items", kind: "other" }),
    { action: "continue" });
  for (const kind of ["none", "str", "bytes", "bytearray"]) {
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

test("short-tail plan", () => {
  assert.deepEqual(
    call({ phase: "plan", size: "3" }),
    { action: "plan", size: "3",
      short_tail_allowed: true });
  assert.deepEqual(
    call({ phase: "plan", size: "0" }),
    { action: "plan", size: "0",
      short_tail_allowed: true });
  assert.throws(
    () => call({ phase: "plan", size: "x" }),
    /not an integer/);
});

test("space guard and unknown phase fail closed", () => {
  assert.throws(
    () => dispatchChunking({
      space_id: "global_legacy", method: "chunking",
      params: { phase: "size", space_id: "space-b" },
    }), /does not match/);
  assert.throws(
    () => call({ phase: "nope" }),
    /unknown batch chunking phase/);
  assert.throws(
    () => call({ phase: "size", kind: "int", lt_one: "yes" }),
    /not boolean/);
});
