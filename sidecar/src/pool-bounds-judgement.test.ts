import assert from "node:assert/strict";
import test from "node:test";
import { PoolBoundsCoreError, dispatchPoolBounds }
  from "./pool-bounds-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchPoolBounds(
    { space_id: "global_legacy", method: "bound", params });
}

test("value clamps to cap, negative to one", () => {
  assert.deepEqual(
    call({ kind: "value", workers: "8", default: "4", cap: "32" }),
    { workers: "8" });
  assert.deepEqual(
    call({ kind: "value", workers: "100000", default: "4", cap: "32" }),
    { workers: "32" });
  assert.deepEqual(
    call({ kind: "value", workers: "-5", default: "4", cap: "32" }),
    { workers: "1" });
  assert.deepEqual(
    call({ kind: "value", workers: "8", default: "4", cap: "4" }),
    { workers: "4" });
});

test("sentinel and malformed kinds fall back bounded", () => {
  for (const kind of ["none", "bool"]) {
    assert.deepEqual(
      call({ kind, workers: null, default: "3", cap: "32" }),
      { workers: "3" });
  }
  assert.deepEqual(
    call({ kind: "invalid", workers: null, default: "3", cap: "32" }),
    { workers: "1" });
  assert.deepEqual(
    call({ kind: "value", workers: "0", default: "4", cap: "32" }),
    { workers: "4" });
  // Default itself is bounded by [1, cap].
  assert.deepEqual(
    call({ kind: "none", workers: null, default: "99", cap: "8" }),
    { workers: "8" });
  assert.deepEqual(
    call({ kind: "none", workers: null, default: "0", cap: "0" }),
    { workers: "1" });
});

test("huge ints stay exact and invalid facts refuse", () => {
  const huge = "1" + "0".repeat(50);
  assert.deepEqual(
    call({ kind: "value", workers: huge, default: "4", cap: huge }),
    { workers: huge });
  assert.throws(
    () => call({ kind: "value", workers: "1.5", default: "4", cap: "32" }),
    (e: unknown) => e instanceof PoolBoundsCoreError &&
      e.reason === "invalid_facts");
  assert.throws(
    () => dispatchPoolBounds({ space_id: "", method: "bound",
      params: { kind: "none", default: "4", cap: "32" } }),
    (e: unknown) => e instanceof PoolBoundsCoreError &&
      e.reason === "space_missing");
});
