import assert from "node:assert/strict";
import test from "node:test";

import {
  NoWindowFlagsCoreError,
  dispatchNoWindowFlags,
} from "./no-window-flags-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchNoWindowFlags({
    space_id: "global_legacy",
    method: "no_window_flags_judgement",
    params,
  });
}

test("platform and flag verdicts", () => {
  assert.deepEqual(call({ op: "platform", is_nt: true }),
    { action: "probe_flag" });
  assert.deepEqual(call({ op: "platform", is_nt: false }),
    { action: "return_zero" });
  assert.deepEqual(
    call({ op: "platform", outcome: "error", error_stage: "name_eq" }),
    { action: "raise_probe", stage: "name_eq" },
  );
  assert.deepEqual(call({ op: "flag", outcome: "flag" }),
    { action: "return_flag" });
  assert.deepEqual(
    call({ op: "flag", outcome: "error", error_stage: "flag_probe" }),
    { action: "raise_probe", stage: "flag_probe" },
  );
});

test("space guard and unknown op/method refuse", () => {
  assert.throws(
    () => dispatchNoWindowFlags({
      space_id: "global_legacy",
      method: "no_window_flags_judgement",
      params: { op: "platform", space_id: "other" },
    }),
    NoWindowFlagsCoreError,
  );
  assert.throws(() => call({ op: "nope" }), NoWindowFlagsCoreError);
  assert.throws(
    () => dispatchNoWindowFlags({
      space_id: "global_legacy", method: "nope", params: {},
    }),
    NoWindowFlagsCoreError,
  );
  assert.throws(
    () => dispatchNoWindowFlags({
      method: "no_window_flags_judgement",
      params: { op: "platform" },
    }),
    NoWindowFlagsCoreError,
  );
});
