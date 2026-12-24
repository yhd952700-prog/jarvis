import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchDeadLetter,
} from "./dead-letter-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchDeadLetter({
    space_id: "global_legacy", method: "dead_letter", params,
  });
}

test("hook callable gate", () => {
  assert.deepEqual(
    call({ phase: "hook", is_callable: true, error_source: null }),
    { action: "continue" });
  assert.deepEqual(
    call({ phase: "hook", is_callable: false, error_source: null }),
    { action: "raise_not_callable" });
  assert.deepEqual(
    call({ phase: "hook", is_callable: null,
           error_source: "hook_probe" }),
    { action: "raise", source: "hook_probe" });
  assert.throws(
    () => call({ phase: "hook", is_callable: "yes" }),
    /is not boolean/);
});

test("table and append probe stages", () => {
  assert.deepEqual(
    call({ phase: "table", error_source: null }),
    { action: "continue" });
  assert.deepEqual(
    call({ phase: "table", error_source: "table_probe" }),
    { action: "raise", source: "table_probe" });
  assert.deepEqual(
    call({ phase: "append", error_source: null }),
    { action: "registered" });
  assert.deepEqual(
    call({ phase: "append", error_source: "append_probe" }),
    { action: "raise", source: "append_probe" });
});

test("space guard and unknown phase fail closed", () => {
  assert.throws(
    () => dispatchDeadLetter({
      space_id: "global_legacy", method: "dead_letter",
      params: { phase: "hook", space_id: "space-b" },
    }), /does not match/);
  assert.throws(
    () => dispatchDeadLetter({
      space_id: "global_legacy", method: "dead_letter",
      params: { phase: "hook", dead_letter_space_id: "space-b" },
    }), /does not match/);
  assert.throws(
    () => call({ phase: "nope" }),
    /unknown dead_letter phase/);
  assert.throws(
    () => dispatchDeadLetter({
      space_id: "", method: "dead_letter",
      params: { phase: "hook" },
    }), /space_id is required/);
});
