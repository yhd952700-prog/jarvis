import assert from "node:assert/strict";
import test from "node:test";

import {
  DeepResearchToolCoreError,
  dispatchDeepResearchTool,
} from "./deep-research-tool-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchDeepResearchTool({
    space_id: "global_legacy",
    method: "deep_research_tool_judgement",
    params,
  });
}

test("question fallback and empty gate", () => {
  assert.deepEqual(
    call({
      phase: "question_gate",
      question_truthy: true,
      stripped_nonempty: true,
    }),
    { action: "proceed", q_form: "question" },
  );
  assert.deepEqual(
    call({
      phase: "question_gate",
      question_truthy: false,
      kw_truthy: true,
      stripped_nonempty: true,
    }),
    { action: "proceed", q_form: "kw" },
  );
  assert.deepEqual(
    call({
      phase: "question_gate",
      question_truthy: false,
      kw_truthy: false,
      stripped_nonempty: false,
    }),
    { action: "fail_empty", q_form: "empty" },
  );
  assert.deepEqual(
    call({ phase: "question_gate", error_source: "probe" }),
    { action: "raise", source: "probe", q_form: "empty" },
  );
});

test("rounds and limit int gates default on failure", () => {
  assert.deepEqual(
    call({ phase: "rounds_gate", value_text: "5" }),
    { action: "proceed", value: "5" },
  );
  assert.deepEqual(call({ phase: "rounds_gate", error_kind: "fail" }), {
    action: "proceed",
    value: "2",
  });
  assert.deepEqual(
    call({ phase: "limit_gate", value_text: "-3" }),
    { action: "proceed", value: "-3" },
  );
  assert.deepEqual(call({ phase: "limit_gate", error_kind: "fail" }), {
    action: "proceed",
    value: "6",
  });
  assert.deepEqual(
    call({
      phase: "rounds_gate",
      error_kind: "raise",
      error_probe: "probe",
    }),
    { action: "raise", source: "probe" },
  );
});

test("outcome status and error inclusion gate", () => {
  assert.deepEqual(
    call({ phase: "outcome_gate", status_ok: true, final_ok: true }),
    { action: "proceed", status: "ok", include_error: false },
  );
  assert.deepEqual(
    call({ phase: "outcome_gate", status_ok: false, final_ok: false }),
    { action: "proceed", status: "no_sources", include_error: true },
  );
  assert.deepEqual(
    call({ phase: "outcome_gate", status_ok: true, final_ok: false }),
    { action: "proceed", status: "ok", include_error: true },
  );
  assert.deepEqual(
    call({ phase: "outcome_gate", error_source: "ok_probe" }),
    { action: "raise", source: "ok_probe" },
  );
});

test("space guard and bad phase fail closed", () => {
  assert.throws(
    () =>
      dispatchDeepResearchTool({
        space_id: "global_legacy",
        method: "deep_research_tool_judgement",
        params: { phase: "rounds_gate", space_id: "other" },
      }),
    DeepResearchToolCoreError,
  );
  assert.throws(
    () =>
      dispatchDeepResearchTool({
        space_id: "global_legacy",
        method: "deep_research_tool_judgement",
        params: {
          phase: "rounds_gate",
          deep_research_tool_space_id: "other",
        },
      }),
    DeepResearchToolCoreError,
  );
  assert.throws(() => call({ phase: "nope" }), DeepResearchToolCoreError);
  assert.throws(
    () =>
      dispatchDeepResearchTool({
        space_id: "",
        method: "deep_research_tool_judgement",
        params: {},
      }),
    DeepResearchToolCoreError,
  );
});
