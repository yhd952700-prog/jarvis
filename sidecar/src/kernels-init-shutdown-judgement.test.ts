// Kernels init/shutdown judgement core tests (dual279 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  KernelsInitShutdownCoreError,
  dispatchKernelsInitShutdown,
} from "./kernels-init-shutdown-judgement.ts";

function transition(params: Record<string, unknown>) {
  return dispatchKernelsInitShutdown({
    space_id: "global_legacy",
    method: "transition",
    params,
  }) as Record<string, unknown>;
}

test("initialize verdict", () => {
  assert.deepEqual(
    transition({ action: "initialize" }),
    { outcome: "allow", target_state: "ready" });
});

test("shutdown verdict", () => {
  assert.deepEqual(
    transition({ action: "shutdown" }),
    { outcome: "allow", target_state: "stopped" });
});

test("bad facts and space claim refused", () => {
  assert.throws(
    () => transition({ action: "pause" }),
    KernelsInitShutdownCoreError);
  assert.throws(
    () => transition({}),
    KernelsInitShutdownCoreError);
  assert.throws(
    () => transition({ action: "initialize",
      space_id: "other" }),
    KernelsInitShutdownCoreError);
  assert.throws(
    () => transition({ action: "shutdown",
      kernels_init_shutdown_space_id: "other" }),
    KernelsInitShutdownCoreError);
  assert.throws(
    () => dispatchKernelsInitShutdown({
      space_id: "global_legacy", method: "drive", params: {} }),
    KernelsInitShutdownCoreError);
});
