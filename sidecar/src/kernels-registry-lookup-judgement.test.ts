// Kernels registry lookup judgement core tests (dual280 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  KernelsRegistryLookupCoreError,
  dispatchKernelsRegistryLookup,
} from "./kernels-registry-lookup-judgement.ts";

function lookup(method: string, params: Record<string, unknown>) {
  return dispatchKernelsRegistryLookup({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

test("get_entry verdicts", () => {
  assert.deepEqual(
    lookup("get_entry", { present: true }),
    { outcome: "found" });
  assert.deepEqual(
    lookup("get_entry", { present: false }),
    { outcome: "missing" });
});

test("read_private verdicts", () => {
  assert.deepEqual(
    lookup("read_private", { present: true }),
    { outcome: "present" });
  assert.deepEqual(
    lookup("read_private", { present: false }),
    { outcome: "absent" });
});

test("bad facts and space claim refused", () => {
  assert.throws(
    () => lookup("get_entry", { present: "yes" }),
    KernelsRegistryLookupCoreError);
  assert.throws(
    () => lookup("read_private", {}),
    KernelsRegistryLookupCoreError);
  assert.throws(
    () => lookup("get_entry",
      { present: true, space_id: "other" }),
    KernelsRegistryLookupCoreError);
  assert.throws(
    () => lookup("read_private",
      { present: false,
        kernels_registry_lookup_space_id: "other" }),
    KernelsRegistryLookupCoreError);
  assert.throws(
    () => dispatchKernelsRegistryLookup({
      space_id: "global_legacy", method: "drive", params: {} }),
    KernelsRegistryLookupCoreError);
});
