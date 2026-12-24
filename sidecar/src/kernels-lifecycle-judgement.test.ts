// Kernels lifecycle judgement core tests (dual275 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  KernelsLifecycleCoreError,
  dispatchKernelsLifecycle,
} from "./kernels-lifecycle-judgement.ts";

function drive(params: Record<string, unknown>) {
  return dispatchKernelsLifecycle({
    space_id: "global_legacy",
    method: "drive",
    params,
  }) as Record<string, unknown>;
}

test("unknown, factory-only and no-instance verdicts", () => {
  assert.deepEqual(
    drive({ phase: "entry", action: "pause", entry_present: false }),
    { outcome: "unknown_kernel", status_code: 404,
      error: "unknown_kernel" });
  assert.deepEqual(
    drive({ phase: "entry", action: "resume", entry_present: true }),
    { outcome: "probe_reason" });
  assert.deepEqual(
    drive({ phase: "reason", action: "pause", reason_present: true }),
    { outcome: "factory_only", status_code: 409,
      error: "factory_only_no_canonical_instance" });
  assert.deepEqual(
    drive({ phase: "reason", action: "pause", reason_present: false }),
    { outcome: "probe_instance" });
  assert.deepEqual(
    drive({ phase: "instance", action: "pause",
      instance_present: false }),
    { outcome: "no_instance", status_code: 409,
      error: "no_instance_present", reason_code: 0 });
  assert.deepEqual(
    drive({ phase: "instance", action: "resume",
      instance_present: false }),
    { outcome: "no_instance", status_code: 409,
      error: "no_instance_present", reason_code: 1 });
  assert.deepEqual(
    drive({ phase: "instance", action: "resume",
      instance_present: true }),
    { outcome: "proceed", action: "resume" });
});

test("outcome verdicts pick done key and illegal transition", () => {
  assert.deepEqual(
    drive({ phase: "outcome", action: "pause", kind: "success" }),
    { outcome: "done", done_key: "paused" });
  assert.deepEqual(
    drive({ phase: "outcome", action: "resume", kind: "success" }),
    { outcome: "done", done_key: "resumed" });
  assert.deepEqual(
    drive({ phase: "outcome", action: "pause", kind: "illegal" }),
    { outcome: "illegal_state_transition", status_code: 409,
      error: "illegal_state_transition" });
});

test("payload space claim and bad action refused", () => {
  assert.throws(
    () => drive({ phase: "entry", action: "pause",
      entry_present: true, space_id: "other" }),
    KernelsLifecycleCoreError);
  assert.throws(
    () => drive({ phase: "entry", action: "restart",
      entry_present: true }),
    KernelsLifecycleCoreError);
});
