// Kernels drive-all judgement core tests (dual277 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  KernelsDriveAllCoreError,
  dispatchKernelsDriveAll,
} from "./kernels-drive-all-judgement.ts";

function drive(params: Record<string, unknown>) {
  return dispatchKernelsDriveAll({
    space_id: "global_legacy",
    method: "drive",
    params,
  }) as Record<string, unknown>;
}

test("entry and absent bucket verdicts", () => {
  assert.deepEqual(drive({ phase: "entry", instance_present: true }),
    { outcome: "drive" });
  assert.deepEqual(drive({ phase: "entry", instance_present: false }),
    { outcome: "probe_reason" });
  assert.deepEqual(drive({ phase: "absent", reason_present: true }),
    { outcome: "no_canonical", bucket: "no_canonical_instance" });
  assert.deepEqual(drive({ phase: "absent", reason_present: false }),
    { outcome: "skipped", bucket: "skipped_not_present" });
});

test("outcome bucket verdicts", () => {
  assert.deepEqual(drive({ phase: "outcome", kind: "success" }),
    { outcome: "done", bucket: "done" });
  assert.deepEqual(drive({ phase: "outcome", kind: "error" }),
    { outcome: "error", bucket: "errors" });
});

test("result key verdicts and space claim refused", () => {
  for (const [action, key] of [
    ["initialize", "initialized"],
    ["shutdown", "shutdown"],
    ["pause", "paused"],
    ["resume", "resumed"],
  ]) {
    assert.deepEqual(drive({ phase: "result_key", action }),
      { outcome: "result_key", result_key: key });
  }
  assert.throws(
    () => drive({ phase: "entry", instance_present: true,
      space_id: "other" }),
    KernelsDriveAllCoreError);
  assert.throws(
    () => drive({ phase: "entry", instance_present: "yes" }),
    KernelsDriveAllCoreError);
  assert.throws(
    () => drive({ phase: "result_key", action: "explode" }),
    KernelsDriveAllCoreError);
});
