import assert from "node:assert/strict";
import test from "node:test";

import {
  AlertSinksCoreError,
  dispatchAlertSinks,
} from "./alert-sinks-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchAlertSinks({
    space_id: "global_legacy",
    method: "alert_sinks_judgement",
    params,
  });
}

test("build verdicts", () => {
  assert.deepEqual(call({ op: "build", urls_present: true }),
    { action: "build", include_apprise: true });
  assert.deepEqual(call({ op: "build", urls_present: false }),
    { action: "build", include_apprise: false });
  assert.deepEqual(
    call({ op: "build", error_stage: "configured" }),
    { action: "raise_probe", stage: "configured" },
  );
});

test("dispatch verdicts", () => {
  assert.deepEqual(
    call({ op: "dispatch_begin", sinks_missing: true }),
    { action: "build" },
  );
  assert.deepEqual(
    call({ op: "dispatch_begin", sinks_missing: false }),
    { action: "iterate" },
  );
  assert.deepEqual(call({ op: "dispatch_sink", outcome: "ok" }),
    { action: "continue" });
  assert.deepEqual(
    call({ op: "dispatch_sink", outcome: "exception" }),
    { action: "log_continue" },
  );
  assert.deepEqual(
    call({ op: "dispatch_sink", error_stage: "send" }),
    { action: "raise_probe", stage: "send" },
  );
});

test("console and base verdicts", () => {
  assert.deepEqual(call({ op: "console_send" }),
    { action: "log" });
  assert.deepEqual(call({ op: "base_send" }),
    { action: "raise_not_implemented" });
});

test("space guard and unknown op/method refuse", () => {
  assert.throws(
    () => dispatchAlertSinks({
      space_id: "global_legacy",
      method: "alert_sinks_judgement",
      params: { op: "build", space_id: "other" },
    }),
    AlertSinksCoreError,
  );
  assert.throws(() => call({ op: "nope" }), AlertSinksCoreError);
  assert.throws(
    () => dispatchAlertSinks({
      space_id: "global_legacy", method: "nope", params: {},
    }),
    AlertSinksCoreError,
  );
  assert.throws(
    () => dispatchAlertSinks({
      method: "alert_sinks_judgement", params: { op: "build" },
    }),
    AlertSinksCoreError,
  );
});
