import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchGovernanceDispatch,
  GovernanceDispatchCoreError,
} from "./governance-dispatch.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchGovernanceDispatch({
    space_id: "global_legacy",
    method,
    params,
  });
}

test("sensitive level is local only, never cloud fallback", () => {
  assert.deepEqual(call("classify_dispatch", { level: "sensitive" }), {
    level: "sensitive",
    channel: "trusted_local_only",
    model_policy: "local_ollama_only",
    cloud_fallback: false,
    credentials_in_context: false,
  });
});

test("public and internal levels keep their channels", () => {
  assert.equal(
    call("classify_dispatch", { level: "public" }).channel,
    "any",
  );
  assert.equal(
    call("classify_dispatch", { level: "internal" }).channel,
    "trusted",
  );
});

test("unknown, empty and null levels judge internal, never public", () => {
  for (const level of ["???", "", null, "  Sensitive "]) {
    const verdict = call("classify_dispatch", { level });
    assert.equal(
      verdict.level,
      level === "  Sensitive " ? "sensitive" : "internal",
    );
  }
});

test("tool categories in rule order, first match wins", () => {
  assert.deepEqual(call("tool_category", { tool_name: "send_email" }), {
    category: "external_send",
    high_risk: true,
  });
  assert.deepEqual(call("tool_category", { tool_name: "delete_file" }), {
    category: "file_delete",
    high_risk: true,
  });
  assert.deepEqual(
    call("tool_category", { tool_name: "computer_click" }),
    { category: "computer_control", high_risk: true },
  );
  assert.deepEqual(call("tool_category", { tool_name: "read_file" }), {
    category: "general",
    high_risk: false,
  });
  // Matches external_send and file_delete: earliest rule wins.
  assert.equal(
    call("tool_category", { tool_name: "send_then_delete" }).category,
    "external_send",
  );
});

test("non-string inputs fail closed, never judged general/public", () => {
  assert.throws(
    () => call("classify_dispatch", { level: 42 }),
    GovernanceDispatchCoreError,
  );
  assert.throws(
    () => call("tool_category", { tool_name: null }),
    GovernanceDispatchCoreError,
  );
  assert.throws(
    () => call("tool_category", {}),
    GovernanceDispatchCoreError,
  );
});

test("space guard: missing envelope and cross-space claim refused", () => {
  assert.throws(
    () =>
      dispatchGovernanceDispatch({
        space_id: "",
        method: "classify_dispatch",
        params: { level: "public" },
      }),
    GovernanceDispatchCoreError,
  );
  assert.throws(
    () =>
      call("classify_dispatch", {
        level: "public",
        governance_dispatch_space_id: "other-space",
      }),
    GovernanceDispatchCoreError,
  );
});

test("unknown method refused", () => {
  assert.throws(() => call("nope", {}), GovernanceDispatchCoreError);
});
