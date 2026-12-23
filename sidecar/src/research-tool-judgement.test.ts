import assert from "node:assert/strict";
import test from "node:test";

import {
  ResearchToolCoreError,
  dispatchResearchTool,
} from "./research-tool-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchResearchTool({
    space_id: "global_legacy",
    method: "research_tool_judgement",
    params,
  });
}

test("web enabled gate", () => {
  assert.deepEqual(call({ phase: "web_enabled", enabled: true }), {
    action: "proceed",
  });
  assert.deepEqual(call({ phase: "web_enabled", enabled: false }), {
    action: "disabled",
  });
  assert.deepEqual(call({ phase: "web_enabled" }), {
    action: "disabled",
  });
  assert.deepEqual(
    call({
      phase: "web_enabled",
      enabled: true,
      error_source: "enabled_probe",
    }),
    { action: "raise", source: "enabled_probe" },
  );
});

test("web report gate and error fallback form", () => {
  assert.deepEqual(call({ phase: "web_report", ok: true }), {
    action: "proceed",
  });
  assert.deepEqual(
    call({ phase: "web_report", ok: true, error_truthy: true }),
    { action: "proceed" },
  );
  assert.deepEqual(
    call({ phase: "web_report", ok: false, error_truthy: true }),
    { action: "failed", msg_form: "error" },
  );
  assert.deepEqual(
    call({ phase: "web_report", ok: false, error_truthy: false }),
    { action: "failed", msg_form: "default" },
  );
  assert.deepEqual(
    call({
      phase: "web_report",
      ok: false,
      error_source: "ok_probe",
    }),
    { action: "raise", source: "ok_probe" },
  );
});

test("knowledge gates and reason fallback form, both tools", () => {
  for (const phase of [
    "knowledge_search_gate",
    "knowledge_ingest_gate",
  ]) {
    assert.deepEqual(call({ phase, available: true }), {
      action: "proceed",
    });
    assert.deepEqual(
      call({ phase, available: true, reason_truthy: true }),
      { action: "proceed" },
    );
    assert.deepEqual(
      call({ phase, available: false, reason_truthy: true }),
      { action: "unavailable", msg_form: "reason" },
    );
    assert.deepEqual(
      call({ phase, available: false, reason_truthy: false }),
      { action: "unavailable", msg_form: "default" },
    );
    assert.deepEqual(
      call({ phase, available: false, error_source: "reason_probe" }),
      { action: "raise", source: "reason_probe" },
    );
  }
});

test("space guard and unknown method/phase fail closed", () => {
  assert.throws(
    () =>
      dispatchResearchTool({
        space_id: "global_legacy",
        method: "research_tool_judgement",
        params: { phase: "web_enabled", space_id: "other-space" },
      }),
    (error: unknown) =>
      error instanceof ResearchToolCoreError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchResearchTool({
        space_id: "global_legacy",
        method: "research_tool_judgement",
        params: {
          phase: "web_enabled",
          research_tool_space_id: "x",
        },
      }),
    (error: unknown) =>
      error instanceof ResearchToolCoreError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchResearchTool({
        space_id: "",
        method: "research_tool_judgement",
        params: { phase: "web_enabled" },
      }),
    (error: unknown) =>
      error instanceof ResearchToolCoreError &&
      error.reason === "space_missing",
  );
  assert.throws(
    () => call({ phase: "nope" }),
    (error: unknown) =>
      error instanceof ResearchToolCoreError &&
      error.reason === "bad_phase",
  );
  assert.throws(
    () =>
      dispatchResearchTool({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    (error: unknown) =>
      error instanceof ResearchToolCoreError &&
      error.reason === "unknown_method",
  );
});
