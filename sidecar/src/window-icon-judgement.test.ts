import assert from "node:assert/strict";
import test from "node:test";

import {
  WindowIconCoreError,
  dispatchWindowIcon,
} from "./window-icon-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchWindowIcon({
    space_id: "global_legacy",
    method: "window_icon_judgement",
    params,
  });
}

test("icon and png pick first probed hit", () => {
  assert.deepEqual(call({ op: "icon", hits: [false, true, true] }), {
    action: "path", index: 1,
  });
  assert.deepEqual(call({ op: "png", hits: [false] }), { action: "none" });
  assert.deepEqual(
    call({ op: "icon", error_stage: "candidate", hits: [false] }),
    { action: "raise_probe", stage: "candidate" },
  );
});

test("data uri verdicts", () => {
  assert.deepEqual(call({ op: "data_uri", present: false }), {
    action: "empty",
  });
  assert.deepEqual(
    call({ op: "data_uri", present: true, outcome: "oserror" }),
    { action: "warn_empty" },
  );
  assert.deepEqual(
    call({ op: "data_uri", present: true, outcome: "ok" }),
    { action: "uri" },
  );
});

test("apply verdicts", () => {
  assert.deepEqual(
    call({ op: "apply", icon_present: true, icon_outcome: "ok" }),
    { action: "true" },
  );
  assert.deepEqual(
    call({
      op: "apply", icon_present: true, icon_outcome: "exception",
      png_present: true, png_outcome: "ok",
    }),
    { action: "true" },
  );
  assert.deepEqual(
    call({
      op: "apply", icon_present: false,
      png_present: true, png_outcome: "exception",
    }),
    { action: "warn_false" },
  );
  assert.deepEqual(call({ op: "apply" }), { action: "false" });
});

test("space guard and unknown op/method refuse", () => {
  assert.throws(
    () => dispatchWindowIcon({
      space_id: "global_legacy",
      method: "window_icon_judgement",
      params: { op: "icon", hits: [], space_id: "other" },
    }),
    WindowIconCoreError,
  );
  assert.throws(() => call({ op: "nope" }), WindowIconCoreError);
  assert.throws(
    () => dispatchWindowIcon({
      space_id: "global_legacy", method: "nope", params: {},
    }),
    WindowIconCoreError,
  );
  assert.throws(
    () => dispatchWindowIcon({
      method: "window_icon_judgement", params: { op: "icon", hits: [] },
    }),
    WindowIconCoreError,
  );
});
