import assert from "node:assert/strict";
import test from "node:test";
import { dispatchMcpPreset } from "./mcp-preset.ts";

function call(
  method: string,
  params: Record<string, unknown>,
  space = "global_legacy",
) {
  return dispatchMcpPreset({
    space_id: space,
    method,
    params,
  }) as Record<string, unknown>;
}

function reason(method: string, params: Record<string, unknown>): string {
  try {
    call(method, params);
  } catch (error) {
    return (error as { reason: string }).reason;
  }
  throw new Error("expected refusal");
}

const base = {
  server_match: [false, false],
  server_enabled: [true, true],
  tools: [{ is_dict: true, name_present: true }],
  requires_credential: false,
  credential_refs_present: true,
  credential_member: false,
  arg_count: 2,
};

test("status four-state priority", () => {
  assert.deepEqual(call("status", base), {
    status: "not_added",
    added: false,
    enabled: false,
    tool_indices: [0],
    requires_credential: false,
    credential_configured: null,
    part_indices: [0, 1, 2],
  });
  // First same-name entry wins even if a later one is enabled.
  assert.equal(
    call("status", {
      ...base,
      server_match: [true, true],
      server_enabled: [false, true],
    }).status,
    "added_disabled",
  );
  assert.equal(
    call("status", {
      ...base,
      server_match: [false, true],
      server_enabled: [false, true],
    }).status,
    "connected",
  );
  const undiscovered = call("status", {
    ...base,
    server_match: [true],
    server_enabled: [true],
    tools: [
      { is_dict: false, name_present: true },
      { is_dict: true, name_present: false },
    ],
  });
  assert.equal(undiscovered.status, "enabled_undiscovered");
  assert.deepEqual(undiscovered.tool_indices, []);
  assert.equal(undiscovered.enabled, true);
});

test("credential tri-state", () => {
  const need = { ...base, requires_credential: true };
  assert.equal(
    call("status", { ...need, credential_refs_present: false })
      .credential_configured,
    null,
  );
  assert.equal(
    call("status", { ...need, credential_member: true })
      .credential_configured,
    true,
  );
  assert.equal(call("status", need).credential_configured, false);
  assert.equal(
    call("status", { ...base, credential_member: true })
      .credential_configured,
    null,
  );
});

test("list, get and install plans", () => {
  const listed = call("list", { presets: [base, { ...base, arg_count: 0 }] });
  const plans = listed.plans as Record<string, unknown>[];
  assert.equal(plans.length, 2);
  assert.deepEqual(plans[1].part_indices, [0]);
  assert.deepEqual(call("get", { id_match: [false, true, true] }), {
    index: 1,
  });
  assert.deepEqual(call("get", { id_match: [false, false] }), {
    index: -1,
  });
  assert.deepEqual(call("install", { env_present: true }), {
    include_env: true,
  });
  assert.deepEqual(call("install", { env_present: false }), {
    include_env: false,
  });
});

test("space guard and unknown method fail closed", () => {
  assert.equal(
    reason("status", { ...base, space_id: "other" }),
    "space_mismatch",
  );
  assert.equal(
    reason("status", { ...base, mcp_preset_space_id: "other" }),
    "space_mismatch",
  );
  assert.equal(reason("nope", {}), "unknown_method");
  assert.throws(
    () =>
      dispatchMcpPreset({ space_id: " ", method: "status", params: base }),
    /space_id is required/,
  );
});
