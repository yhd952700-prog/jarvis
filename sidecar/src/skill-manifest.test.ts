import assert from "node:assert/strict";
import test from "node:test";
import { dispatchSkillManifest } from "./skill-manifest.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchSkillManifest({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

test("normalize dedupes, sorts, maps aliases, high-risk subset", () => {
  const out = call("normalize", {
    actions: ["filesystem.read", "filesystem.read",
      "computer_terminal.run_script"],
    files: [{ access: "write", paths: [{ absolute: false, dotdot: false }] }],
    accounts: [{ access: "use_account" }],
    network: [{
      access: "network",
      host_scheme: false, host_slash: false,
      host_at: false, host_space: false,
    }],
  });
  assert.deepEqual(out.permissions, [
    "browser_network.scoped_network",
    "computer_terminal.run_script",
    "external_mcp.use_authorized_account",
    "filesystem.edit",
    "filesystem.read",
  ]);
  assert.deepEqual(out.requires_approval, [
    "computer_terminal.run_script",
    "external_mcp.use_authorized_account",
  ]);
});

test("rejection order: unknown action, file path, network host", () => {
  const unknown = call("normalize", {
    actions: ["filesystem.read", "root.everything"],
    files: [{ access: "read", paths: [{ absolute: true, dotdot: false }] }],
    accounts: [],
    network: [],
  });
  assert.deepEqual(unknown.error, { code: "unknown_permission", index: 1 });
  const path = call("normalize", {
    actions: [],
    files: [{ access: "read", paths: [{ absolute: false, dotdot: true }] }],
    accounts: [],
    network: [{
      access: "browse",
      host_scheme: true, host_slash: true,
      host_at: false, host_space: false,
    }],
  });
  assert.deepEqual(path.error, { code: "file_path", index: 0 });
  const host = call("normalize", {
    actions: [],
    files: [],
    accounts: [],
    network: [{
      access: "browse",
      host_scheme: false, host_slash: false,
      host_at: true, host_space: false,
    }],
  });
  assert.deepEqual(host.error, { code: "network_host", index: 0 });
});

test("declared legacy ordering and approval gate", () => {
  const legacy = call("declared", {
    rows: [
      { identity: 0, rank: 1 },
      { identity: 1, rank: 0 },
      { identity: 0, rank: 1 },
    ],
  });
  assert.deepEqual(legacy.ordered, [1, 0]);
  assert.deepEqual(
    call("approval", { requires_count: 2, confirmed: false }),
    { problem: true });
  assert.deepEqual(
    call("approval", { requires_count: 2, confirmed: true }),
    { problem: false });
  assert.deepEqual(
    call("approval", { requires_count: 0, confirmed: false }),
    { problem: false });
});

test("space guard refuses cross-space payload claim", () => {
  assert.throws(
    () =>
      dispatchSkillManifest({
        space_id: "global_legacy",
        method: "approval",
        params: {
          requires_count: 0,
          confirmed: false,
          skill_manifest_space_id: "space-2",
        },
      }),
    /space/,
  );
});
