import assert from "node:assert/strict";
import test from "node:test";

import {
  MemoryToolCoreError,
  dispatchMemoryTool,
} from "./memory-tool-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchMemoryTool({
    space_id: "global_legacy",
    method: "memory_tool_judgement",
    params,
  });
}

test("dispatch: old elif order, first match wins, else unknown", () => {
  assert.deepEqual(call({ phase: "dispatch", eq: [true] }), {
    action: "add",
  });
  assert.deepEqual(
    call({ phase: "dispatch", eq: [false, true, true] }),
    { action: "get" },
  );
  assert.deepEqual(
    call({ phase: "dispatch", eq: [false, false, true] }),
    { action: "search" },
  );
  assert.deepEqual(
    call({ phase: "dispatch", eq: [false, false, false, true] }),
    { action: "list" },
  );
  assert.deepEqual(
    call({
      phase: "dispatch",
      eq: [false, false, false, false, true],
    }),
    { action: "remove" },
  );
  assert.deepEqual(
    call({
      phase: "dispatch",
      eq: [false, false, false, false, false, true],
    }),
    { action: "clear" },
  );
  assert.deepEqual(
    call({
      phase: "dispatch",
      eq: [false, false, false, false, false, false],
    }),
    { action: "unknown" },
  );
  assert.deepEqual(call({ phase: "dispatch", eq: [] }), {
    action: "unknown",
  });
  assert.deepEqual(
    call({ phase: "dispatch", error_source: "eq_2", eq: [true] }),
    { action: "raise", source: "eq_2" },
  );
});

test("gate: required field per operation, list/clear ungated", () => {
  assert.deepEqual(
    call({ phase: "gate", operation: "add", present: false }),
    { action: "content_required" },
  );
  assert.deepEqual(
    call({ phase: "gate", operation: "add", present: true }),
    { action: "proceed" },
  );
  assert.deepEqual(
    call({ phase: "gate", operation: "get", present: false }),
    { action: "item_id_required" },
  );
  assert.deepEqual(
    call({ phase: "gate", operation: "remove", present: false }),
    { action: "item_id_required" },
  );
  assert.deepEqual(
    call({ phase: "gate", operation: "search", present: false }),
    { action: "query_required" },
  );
  assert.deepEqual(
    call({ phase: "gate", operation: "search", present: true }),
    { action: "proceed" },
  );
  assert.deepEqual(
    call({ phase: "gate", operation: "list", present: false }),
    { action: "proceed" },
  );
  assert.deepEqual(
    call({ phase: "gate", operation: "clear", present: false }),
    { action: "proceed" },
  );
  assert.deepEqual(
    call({
      phase: "gate",
      operation: "add",
      error_source: "present_probe",
    }),
    { action: "raise", source: "present_probe" },
  );
});

test("found: get item presence verdict", () => {
  assert.deepEqual(call({ phase: "found", item_present: true }), {
    action: "found",
  });
  assert.deepEqual(call({ phase: "found", item_present: false }), {
    action: "not_found",
  });
});

test("priority: value attribute form vs str form", () => {
  assert.deepEqual(call({ phase: "priority", has_value: true }), {
    action: "value",
  });
  assert.deepEqual(call({ phase: "priority", has_value: false }), {
    action: "str",
  });
  assert.deepEqual(
    call({ phase: "priority", error_source: "priority_probe" }),
    { action: "raise", source: "priority_probe" },
  );
});

test("space guard and bad phase/method refuse", () => {
  assert.throws(
    () =>
      dispatchMemoryTool({
        space_id: "global_legacy",
        method: "memory_tool_judgement",
        params: { phase: "dispatch", space_id: "other" },
      }),
    MemoryToolCoreError,
  );
  assert.throws(
    () =>
      dispatchMemoryTool({
        space_id: "global_legacy",
        method: "memory_tool_judgement",
        params: {
          phase: "dispatch",
          memory_tool_space_id: "other",
        },
      }),
    MemoryToolCoreError,
  );
  assert.throws(() => call({ phase: "nope" }), MemoryToolCoreError);
  assert.throws(
    () =>
      dispatchMemoryTool({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    MemoryToolCoreError,
  );
  assert.throws(
    () =>
      dispatchMemoryTool({
        method: "memory_tool_judgement",
        params: { phase: "dispatch" },
      }),
    MemoryToolCoreError,
  );
});
