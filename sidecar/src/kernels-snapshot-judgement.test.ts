// Kernels snapshot judgement core tests (dual276 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  KernelsSnapshotCoreError,
  dispatchKernelsSnapshot,
} from "./kernels-snapshot-judgement.ts";

function snap(params: Record<string, unknown>) {
  return dispatchKernelsSnapshot({
    space_id: "global_legacy",
    method: "snapshot",
    params,
  }) as Record<string, unknown>;
}
function gap(params: Record<string, unknown>) {
  return dispatchKernelsSnapshot({
    space_id: "global_legacy",
    method: "gap",
    params,
  }) as Record<string, unknown>;
}

test("entry and reason verdicts", () => {
  assert.deepEqual(snap({ phase: "entry", instance_present: true }),
    { outcome: "present", has_instance: true });
  assert.deepEqual(snap({ phase: "entry", instance_present: false }),
    { outcome: "absent", has_instance: false });
  assert.deepEqual(snap({ phase: "reason", reason_present: true }),
    { outcome: "reason_entry", reason_source: "entry" });
  assert.deepEqual(snap({ phase: "reason", reason_present: false }),
    { outcome: "reason_default", reason_source: "default" });
});

test("lifecycle source verdicts", () => {
  assert.deepEqual(snap({ phase: "lifecycle", kind: "none" }),
    { outcome: "lifecycle_null", lifecycle_source: "null" });
  assert.deepEqual(snap({ phase: "lifecycle", kind: "enum" }),
    { outcome: "lifecycle_enum", lifecycle_source: "enum_value" });
  assert.deepEqual(snap({ phase: "lifecycle", kind: "other" }),
    { outcome: "lifecycle_str", lifecycle_source: "str" });
});

test("gap verdicts and space claim refused", () => {
  assert.deepEqual(gap({ phase: "entry", instance_present: false }),
    { outcome: "skip", include: false });
  assert.deepEqual(gap({ phase: "entry", instance_present: true }),
    { outcome: "probe_lifecycle" });
  assert.deepEqual(
    gap({ phase: "lifecycle", is_none: true,
      is_uninitialized: false }),
    { outcome: "include", include: true });
  assert.deepEqual(
    gap({ phase: "lifecycle", is_none: false,
      is_uninitialized: true }),
    { outcome: "include", include: true });
  assert.deepEqual(
    gap({ phase: "lifecycle", is_none: false,
      is_uninitialized: false }),
    { outcome: "exclude", include: false });
  assert.throws(
    () => snap({ phase: "entry", instance_present: true,
      space_id: "other" }),
    KernelsSnapshotCoreError);
  assert.throws(
    () => snap({ phase: "entry", instance_present: "yes" }),
    KernelsSnapshotCoreError);
});
