import assert from "node:assert/strict";
import test from "node:test";

import {
  TrayIconsCoreError,
  dispatchTrayIcons,
} from "./tray-icons-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchTrayIcons({
    space_id: "global_legacy",
    method: "tray_icons_judgement",
    params,
  });
}

test("candidate dirs include override only when present", () => {
  assert.deepEqual(call({ op: "candidate_dirs", override_present: true }), {
    action: "ok",
    include_override: true,
  });
  assert.deepEqual(call({ op: "candidate_dirs", override_present: false }), {
    action: "ok",
    include_override: false,
  });
  assert.deepEqual(
    call({ op: "candidate_dirs", error_stage: "packaged" }),
    { action: "raise_probe", stage: "packaged" },
  );
});

test("asset picks first probed hit in priority order", () => {
  assert.deepEqual(
    call({ op: "asset", hits: [false, true, true] }),
    { action: "asset", index: 1 },
  );
  assert.deepEqual(call({ op: "asset", hits: [false, false] }), {
    action: "none",
  });
  assert.deepEqual(
    call({ op: "asset", error_stage: "candidate", hits: [false] }),
    { action: "raise_probe", stage: "candidate" },
  );
});

test("resolve falls to placeholder on missing or falsy asset", () => {
  assert.deepEqual(
    call({ op: "resolve", hits: [true], asset_truthy: true }),
    { action: "asset", index: 0 },
  );
  assert.deepEqual(
    call({ op: "resolve", hits: [true], asset_truthy: false }),
    { action: "placeholder" },
  );
  assert.deepEqual(call({ op: "resolve", hits: [false] }), {
    action: "placeholder",
  });
});

test("placeholder writes only when absent", () => {
  assert.deepEqual(call({ op: "placeholder", exists: false }), {
    action: "write",
  });
  assert.deepEqual(call({ op: "placeholder", exists: true }), {
    action: "keep",
  });
  assert.deepEqual(
    call({ op: "placeholder", error_stage: "mkdir" }),
    { action: "raise_probe", stage: "mkdir" },
  );
});

test("space guard and unknown op/method refuse", () => {
  assert.throws(
    () =>
      dispatchTrayIcons({
        space_id: "global_legacy",
        method: "tray_icons_judgement",
        params: { op: "asset", hits: [], space_id: "other" },
      }),
    TrayIconsCoreError,
  );
  assert.throws(() => call({ op: "nope" }), TrayIconsCoreError);
  assert.throws(
    () =>
      dispatchTrayIcons({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    TrayIconsCoreError,
  );
  assert.throws(
    () =>
      dispatchTrayIcons({
        method: "tray_icons_judgement",
        params: { op: "asset", hits: [] },
      }),
    TrayIconsCoreError,
  );
});
