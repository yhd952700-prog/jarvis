import assert from "node:assert/strict";
import test from "node:test";

import {
  BuiltinWrapperCoreError,
  dispatchBuiltinWrapper,
} from "./builtin-wrapper-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchBuiltinWrapper({
    space_id: "global_legacy",
    method: "builtin_wrapper_judgement",
    params,
  });
}

test("fallback selection and empty gates", () => {
  assert.deepEqual(
    call({
      phase: "select_gate",
      tool: "calculate",
      primary_truthy: true,
      stripped_nonempty: true,
    }),
    { action: "proceed", form: "primary" },
  );
  assert.deepEqual(
    call({
      phase: "select_gate",
      tool: "knowledge_search",
      primary_truthy: false,
      kw_truthy: true,
      stripped_nonempty: true,
    }),
    { action: "proceed", form: "kw" },
  );
  assert.deepEqual(
    call({
      phase: "select_gate",
      tool: "calculate",
      primary_truthy: false,
      kw_truthy: false,
      stripped_nonempty: false,
    }),
    { action: "fail_empty", form: "empty", message_key: "empty_expression" },
  );
  assert.deepEqual(
    call({
      phase: "select_gate",
      tool: "knowledge_ingest",
      primary_truthy: true,
      stripped_nonempty: false,
    }),
    { action: "fail_empty", form: "primary", message_key: "empty_text" },
  );
  assert.deepEqual(
    call({
      phase: "select_gate",
      tool: "web_search",
      error_source: "probe",
    }),
    { action: "raise", source: "probe", form: "empty" },
  );
});

test("call gate int and title forms", () => {
  assert.deepEqual(call({ phase: "call_gate", value_text: "5" }), {
    action: "proceed",
    value: "5",
  });
  assert.deepEqual(call({ phase: "call_gate", title_nonempty: true }), {
    action: "proceed",
    title_form: "title",
  });
  assert.deepEqual(call({ phase: "call_gate", title_nonempty: false }), {
    action: "proceed",
    title_form: "none",
  });
  assert.deepEqual(call({ phase: "call_gate" }), { action: "proceed" });
  assert.deepEqual(
    call({ phase: "call_gate", error_source: "probe" }),
    { action: "raise", source: "probe" },
  );
});

test("outcome gate failure prefixes", () => {
  assert.deepEqual(
    call({ phase: "outcome_gate", tool: "calculate", ok_truthy: true }),
    { action: "dump" },
  );
  assert.deepEqual(
    call({ phase: "outcome_gate", tool: "calculate", ok_truthy: false }),
    { action: "fail", message_key: "calculate_failed" },
  );
  assert.deepEqual(
    call({
      phase: "outcome_gate",
      tool: "knowledge_search",
      ok_truthy: false,
    }),
    { action: "fail", message_key: "knowledge_search_failed" },
  );
  assert.deepEqual(
    call({
      phase: "outcome_gate",
      tool: "knowledge_ingest",
      ok_truthy: false,
    }),
    { action: "fail", message_key: "knowledge_ingest_failed" },
  );
  assert.deepEqual(
    call({ phase: "outcome_gate", tool: "web_search", ok_truthy: false }),
    { action: "fail", message_key: "web_search_failed" },
  );
  assert.deepEqual(
    call({ phase: "outcome_gate", error_source: "ok_probe" }),
    { action: "raise", source: "ok_probe" },
  );
});

test("space guard and bad phase fail closed", () => {
  assert.throws(
    () =>
      dispatchBuiltinWrapper({
        space_id: "global_legacy",
        method: "builtin_wrapper_judgement",
        params: { phase: "call_gate", space_id: "other" },
      }),
    BuiltinWrapperCoreError,
  );
  assert.throws(
    () =>
      dispatchBuiltinWrapper({
        space_id: "global_legacy",
        method: "builtin_wrapper_judgement",
        params: {
          phase: "call_gate",
          builtin_wrapper_space_id: "other",
        },
      }),
    BuiltinWrapperCoreError,
  );
  assert.throws(() => call({ phase: "nope" }), BuiltinWrapperCoreError);
  assert.throws(
    () =>
      dispatchBuiltinWrapper({
        space_id: "",
        method: "builtin_wrapper_judgement",
        params: {},
      }),
    BuiltinWrapperCoreError,
  );
});
