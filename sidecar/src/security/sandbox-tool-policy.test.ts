// Negative tests for the OpenClaw sandbox/tool-policy ports
// (validate-sandbox-security, network-mode, mount-plan, tool-policy).
// Task-mandated refusals: host-root/home/credential binds, host and
// privileged network, unregistered tools, deny-over-allow, forged
// read-only names. Run: node --test sidecar/src/security/
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import { prepareMountPlan } from "./mount-plan.ts";
import { getBlockedNetworkModeReason } from "./network-mode.ts";
import { dispatchSecurity } from "./security-dispatch.ts";
import {
  decideToolCall,
  intersectToolAllowlists,
  isToolAllowed,
  resolveToolPolicy,
} from "./tool-policy.ts";
import {
  getBlockedBindReason,
  SandboxSecurityError,
  validateSandboxSecurity,
} from "./validate-sandbox-security.ts";

const HOME = "/home/tester";

function refusal(cfg: Parameters<typeof validateSandboxSecurity>[0]): string {
  try {
    validateSandboxSecurity(cfg);
  } catch (error) {
    assert.ok(error instanceof SandboxSecurityError);
    return error.reason;
  }
  throw new Error(`expected refusal for ${JSON.stringify(cfg)}`);
}

test("bind mounts of host root, home and credential dirs are refused", () => {
  assert.equal(refusal({ binds: ["/:/data"], homeDir: HOME }), "bind_blocked");
  assert.equal(refusal({ binds: [`${HOME}:/data`], homeDir: HOME }), "bind_blocked");
  assert.equal(refusal({ binds: [`${HOME}/.ssh:/data`], homeDir: HOME }), "bind_blocked");
  assert.equal(refusal({ binds: [`${HOME}/.aws/credentials:/data`], homeDir: HOME }), "bind_blocked");
  assert.equal(refusal({ binds: ["/etc:/data"], homeDir: HOME }), "bind_blocked");
  assert.equal(refusal({ binds: ["/var/run/docker.sock:/sock"], homeDir: HOME }), "bind_blocked");
  assert.equal(refusal({ binds: ["relative/path:/data"], homeDir: HOME }), "bind_blocked");
  assert.equal(getBlockedBindReason(`${HOME}/.gnupg:/data`, HOME)?.kind, "targets");
  assert.equal(getBlockedBindReason("/:/data", HOME)?.kind, "covers");
});

test("symlink inside an allowed root cannot smuggle a blocked target", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "jarvis-vuln2-"));
  try {
    const link = path.join(dir, "link");
    // Windows: /etc is not a blocked path there; junction to the
    // system dir is the equivalent smuggle target.
    const target = process.platform === "win32"
      ? (process.env.SystemRoot ?? "C:\\Windows")
      : "/etc";
    fs.symlinkSync(target, link, "junction");
    assert.equal(
      refusal({ binds: [`${link}:/data`], allowedSourceRoots: [dir], homeDir: HOME }),
      "bind_blocked",
    );
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

test("allowed roots, reserved targets and escape hatches", () => {
  assert.equal(
    refusal({ binds: ["/srv/other:/data"], allowedSourceRoots: ["/srv/mine"], homeDir: HOME }),
    "bind_outside_allowed_roots",
  );
  assert.equal(refusal({ binds: ["/srv/mine:/workspace"], homeDir: HOME }), "reserved_container_target");
  assert.equal(refusal({ binds: ["/srv/mine:/agent/sub"], homeDir: HOME }), "reserved_container_target");
  assert.equal(
    refusal({ binds: ["/etc:/data"], dangerouslyAllowExternalBindSources: true } as never),
    "dangerous_option_forbidden",
  );
  // A project path under home is fine.
  validateSandboxSecurity({ binds: [`${HOME}/project:/data:ro`], homeDir: HOME });
});

test("host, privileged and namespace-join network modes are refused", () => {
  assert.equal(refusal({ network: "host" }), "network_mode_blocked");
  assert.equal(refusal({ network: " HOST " }), "network_mode_blocked");
  assert.equal(refusal({ network: "privileged" }), "network_mode_blocked");
  assert.equal(refusal({ network: "container:other" }), "network_mode_blocked");
  assert.equal(refusal({ network: "ns:/proc/1/ns/net" }), "network_mode_blocked");
  assert.equal(
    refusal({ network: "slirp4netns:allow_host_loopback=true", backend: "podman" }),
    "network_mode_blocked",
  );
  assert.equal(refusal({ network: "pasta:--map-host-loopback,10.0.2.100", backend: "podman" }), "network_mode_blocked");
  assert.equal(getBlockedNetworkModeReason({ network: "bridge" }), null);
  validateSandboxSecurity({ network: "none" });
  validateSandboxSecurity({ network: "bridge" });
});

test("privileged, dangerous caps, devices, unconfined profiles refused", () => {
  assert.equal(refusal({ privileged: true }), "privileged_forbidden");
  assert.equal(refusal({ capAdd: ["SYS_ADMIN"] }), "dangerous_capability");
  assert.equal(refusal({ capAdd: ["all"] }), "dangerous_capability");
  assert.equal(refusal({ devices: ["/dev/kvm"] }), "device_passthrough_forbidden");
  assert.equal(refusal({ seccompProfile: "unconfined" }), "seccomp_profile_unconfined");
  assert.equal(refusal({ apparmorProfile: "Unconfined" }), "apparmor_profile_unconfined");
  validateSandboxSecurity({ capAdd: ["NET_BIND_SERVICE"], seccompProfile: "default" });
});

test("mount plan: duplicates, overlaps, unknown options, read-only default", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "jarvis-vuln2-"));
  try {
    const plan = prepareMountPlan([`${dir}:/data`], { homeDir: HOME });
    assert.equal(plan[0]?.readOnly, true);
    assert.throws(
      () => prepareMountPlan([`${dir}:/data`, `${dir}:/data`], { homeDir: HOME }),
      /mounted twice/,
    );
    assert.throws(
      () => prepareMountPlan([`${dir}:/data`, `${dir}:/data/sub`], { homeDir: HOME }),
      /overlaps/,
    );
    assert.throws(
      () => prepareMountPlan([`${dir}:/data:bogusopt`], { homeDir: HOME }),
      /unknown options/,
    );
    assert.throws(() => prepareMountPlan(["/etc:/data"], { homeDir: HOME }), /blocked path/);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

test("tool policy: default deny, unregistered and forged read-only refused", () => {
  assert.equal(decideToolCall({ tool: "list_bots" }).allowed, true);
  assert.equal(decideToolCall({ tool: "exec" }).allowed, false);
  assert.equal(decideToolCall({ tool: "list_bots_evil" }).allowed, false);
  assert.equal(decideToolCall({ tool: "list_" }).allowed, false);
  assert.equal(
    decideToolCall({ tool: "read_everything", annotations: { readOnly: true } }).allowed,
    false,
  );
  assert.equal(decideToolCall({ tool: "" }).allowed, false);
});

test("tool policy: deny wins over allow, glob and group expansion", () => {
  const registry = { groups: { "group:read": ["list_bots", "list_models"] } };
  assert.equal(
    decideToolCall({
      tool: "list_bots",
      global: { allow: ["list_*"], deny: ["list_bots"] },
    }).reason,
    "denied_by_deny_list",
  );
  assert.equal(
    decideToolCall({ tool: "list_models", global: { allow: ["group:read"] }, registry }).allowed,
    true,
  );
  assert.equal(
    decideToolCall({
      tool: "list_models",
      global: { allow: ["group:read"], deny: ["group:read"] },
      registry,
    }).allowed,
    false,
  );
  // Explicit empty allow allows nothing.
  assert.equal(isToolAllowed({ allow: [] }, "list_bots"), false);
  // Agent layer overrides global; alsoAllow extends.
  const resolved = resolveToolPolicy({
    agent: { allow: ["list_bots"], alsoAllow: ["list_models"] },
    global: { allow: ["exec"] },
  });
  assert.deepEqual(resolved.allow.sort(), ["list_bots", "list_models"]);
  assert.equal(resolved.sources.allow, "agent");
});

test("tool policy: allowlist intersection only narrows", () => {
  assert.deepEqual(intersectToolAllowlists(["a", "b"], ["b", "c"]), ["b"]);
  assert.deepEqual(intersectToolAllowlists(undefined, ["a"]), ["a"]);
  assert.equal(intersectToolAllowlists(undefined, undefined), undefined);
});

test("dispatch: sandbox_validate shapes mounts/env, refuses without space", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "jarvis-vuln2-"));
  try {
    const outcome = dispatchSecurity({
      space_id: "sp1",
      method: "sandbox_validate",
      params: {
        binds: [`${dir}:/data:ro`],
        allowed_roots: [dir],
        network_mode: "none",
        env: { PATH: "/usr/bin", SECRET_KEY: "x", MY_AUTH_TOKEN: "y" },
      },
    }) as { mounts: unknown[]; env: Record<string, string>; blocked_env: string[] };
    assert.equal(outcome.mounts.length, 1);
    assert.deepEqual(outcome.env, { PATH: "/usr/bin" });
    assert.ok(outcome.blocked_env.includes("SECRET_KEY"));
    assert.throws(
      () => dispatchSecurity({ space_id: "", method: "sandbox_validate", params: {} }),
      /space_id is required/,
    );
    assert.throws(
      () =>
        dispatchSecurity({
          space_id: "sp1",
          method: "sandbox_validate",
          params: { binds: [`${HOME}/.ssh:/data`], home_dir: HOME },
        }),
      /blocked path/,
    );
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});
