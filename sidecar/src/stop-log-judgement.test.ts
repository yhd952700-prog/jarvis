import assert from "node:assert/strict";
import test from "node:test";

import {
  StopLogCoreError,
  dispatchStopLog,
} from "./stop-log-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchStopLog({
    space_id: "global_legacy",
    method: "stop_log_judgement",
    params,
  });
}

test("describe verdicts", () => {
  assert.deepEqual(call({
    op: "describe", source_present: true, pid_present: true,
    graceful_state: "true", forced_state: "false",
  }), {
    action: "line", source: "value", pid: "value",
    graceful: "True", forced: "False",
  });
  assert.deepEqual(call({
    op: "describe", source_present: false, pid_present: false,
    graceful_state: "none", forced_state: "none",
  }), {
    action: "line", source: "unknown", pid: "unknown",
    graceful: "unknown", forced: "unknown",
  });
  assert.deepEqual(
    call({ op: "describe", error_stage: "pid" }),
    { action: "raise_probe", stage: "pid" },
  );
});

test("append verdicts", () => {
  assert.deepEqual(call({ op: "append", outcome: "ok" }),
    { action: "true" });
  assert.deepEqual(call({ op: "append", outcome: "oserror" }),
    { action: "false" });
  assert.deepEqual(
    call({ op: "append", error_stage: "stamp" }),
    { action: "raise_probe", stage: "stamp" },
  );
});

test("space guard and unknown op/method refuse", () => {
  assert.throws(
    () => dispatchStopLog({
      space_id: "global_legacy",
      method: "stop_log_judgement",
      params: { op: "describe", space_id: "other" },
    }),
    StopLogCoreError,
  );
  assert.throws(() => call({ op: "nope" }), StopLogCoreError);
  assert.throws(
    () => dispatchStopLog({
      space_id: "global_legacy", method: "nope", params: {},
    }),
    StopLogCoreError,
  );
  assert.throws(
    () => dispatchStopLog({
      method: "stop_log_judgement", params: { op: "describe" },
    }),
    StopLogCoreError,
  );
});
