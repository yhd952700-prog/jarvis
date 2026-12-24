import assert from "node:assert/strict";
import test from "node:test";

import {
  ListenerRemoveCoreError,
  dispatchListenerRemove,
} from "./listener-remove-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchListenerRemove({
    space_id: "global_legacy",
    method: "listener_remove_judgement",
    params,
  });
}

test("remove verdicts", () => {
  assert.deepEqual(call({ op: "remove", outcome: "removed" }),
    { action: "return_true" });
  assert.deepEqual(
    call({ op: "remove", outcome: "error", error_is_value_error: true }),
    { action: "return_false" },
  );
  assert.deepEqual(
    call({
      op: "remove", outcome: "error",
      error_is_value_error: false, error_stage: "remove_call",
    }),
    { action: "raise_probe", stage: "remove_call" },
  );
  assert.deepEqual(
    call({ op: "remove", error_stage: "listeners_attr" }),
    { action: "raise_probe", stage: "listeners_attr" },
  );
});

test("space guard and unknown op/method refuse", () => {
  assert.throws(
    () => dispatchListenerRemove({
      space_id: "global_legacy",
      method: "listener_remove_judgement",
      params: { op: "remove", space_id: "other" },
    }),
    ListenerRemoveCoreError,
  );
  assert.throws(() => call({ op: "nope" }), ListenerRemoveCoreError);
  assert.throws(
    () => dispatchListenerRemove({
      space_id: "global_legacy", method: "nope", params: {},
    }),
    ListenerRemoveCoreError,
  );
  assert.throws(
    () => dispatchListenerRemove({
      method: "listener_remove_judgement", params: { op: "remove" },
    }),
    ListenerRemoveCoreError,
  );
});
