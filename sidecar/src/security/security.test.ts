import assert from "node:assert/strict";
import { test } from "node:test";

import { splitSandboxBindSpec } from "./bind-spec.ts";
import { detectWindowsHardline, whatifPreviewIsReal } from "./command-hardline.ts";
import {
  acpAnswersAlone,
  acpFileEditWithin,
  acpPermissionCommand,
  answersAlone,
  permissionCommand,
} from "./permission-command.ts";
import { sanitizeEnvVars, sanitizeExplicitSandboxEnvVars } from "./sanitize-env-vars.ts";

// --- OpenClaw sanitize-env-vars: credentials never enter the sandbox env ---
test("secret-named env vars are blocked, benign ones allowed", () => {
  const r = sanitizeEnvVars({
    PATH: "/usr/bin",
    OPENAI_API_KEY: "sk-x",
    MY_TOKEN: "t",
    DB_PASSWORD: "p",
    AWS_SECRET_ACCESS_KEY: "a",
    SERVICE_ADMIN_KEY: "k",
    LANG: "en_US.UTF-8",
  });
  assert.deepEqual(Object.keys(r.allowed).sort(), ["LANG", "PATH"]);
  assert.deepEqual(
    r.blocked.sort(),
    ["AWS_SECRET_ACCESS_KEY", "DB_PASSWORD", "MY_TOKEN", "OPENAI_API_KEY", "SERVICE_ADMIN_KEY"],
  );
});

test("injected known-secret and gateway-credential names are blocked", () => {
  const r = sanitizeEnvVars(
    { CUSTOM_CRED: "v", GW_ONLY: "v", PATH: "/bin" },
    { knownSecretNames: ["custom_cred"], gatewayCredentialNames: ["GW_ONLY"] },
  );
  assert.deepEqual(r.blocked.sort(), ["CUSTOM_CRED", "GW_ONLY"]);
  assert.deepEqual(Object.keys(r.allowed), ["PATH"]);
});

test("strict mode blocks anything not on the allow list", () => {
  const r = sanitizeEnvVars({ PATH: "/bin", RANDOM_FLAG: "1" }, { strictMode: true });
  assert.deepEqual(Object.keys(r.allowed), ["PATH"]);
  assert.deepEqual(r.blocked, ["RANDOM_FLAG"]);
});

test("null-byte values are blocked even for explicit env", () => {
  const r = sanitizeExplicitSandboxEnvVars({ FOO: "a\0b", BAR: "ok" });
  assert.deepEqual(r.blocked, ["FOO"]);
  assert.deepEqual(Object.keys(r.allowed), ["BAR"]);
});

// --- OpenClaw bind-spec ---
test("bind spec splits host/container/options incl. Windows drive", () => {
  assert.deepEqual(splitSandboxBindSpec("/host/dir:/workspace:ro"), {
    host: "/host/dir",
    container: "/workspace",
    options: "ro",
  });
  assert.deepEqual(splitSandboxBindSpec("C:\\data:/workspace"), {
    host: "C:\\data",
    container: "/workspace",
    options: "",
  });
  assert.equal(splitSandboxBindSpec("no-separator"), null);
});

// --- OpenMausBot permission-command: default floor denies self-answering ---
test("permissionCommand preserves bytes and rejects bad cwd/null", () => {
  assert.deepEqual(permissionCommand("ls  -la\n", "/tmp"), { command: "ls  -la\n", cwd: "/tmp" });
  assert.equal(permissionCommand("ls", "relative"), undefined);
  assert.equal(permissionCommand("ls\0x", "/tmp"), undefined);
  assert.equal(permissionCommand("   ", "/tmp"), undefined);
});

test("with no safety floor injected, nothing answers alone (always ask)", () => {
  assert.equal(answersAlone("ls -la"), false);
  assert.equal(answersAlone(["ls", "-la"]), false);
  assert.equal(acpAnswersAlone({ command: "ls -la" }), false);
  assert.equal(acpAnswersAlone({ CommandLine: "rm -rf /" }), false);
});

test("contradictory ACP spellings are rejected, not chosen", () => {
  assert.equal(
    acpPermissionCommand({ command: "ls", CommandLine: "rm -rf /", cwd: "/tmp" }, undefined),
    undefined,
  );
  assert.equal(
    acpPermissionCommand({ command: "ls", cwd: "/tmp", workdir: "/etc" }, undefined),
    undefined,
  );
  assert.deepEqual(acpPermissionCommand({ command: "ls", cwd: "/tmp" }, undefined), {
    command: "ls",
    cwd: "/tmp",
  });
});

test("file edit within root: inside passes, escape and command-carrying fail", () => {
  const root = process.cwd();
  assert.equal(
    acpFileEditWithin({ kind: "edit", rawInput: {}, locations: [{ path: root + "/a.txt" }] }, root),
    true,
  );
  assert.equal(
    acpFileEditWithin({ kind: "edit", rawInput: {}, locations: [{ path: "/etc/passwd" }] }, root),
    false,
  );
  assert.equal(
    acpFileEditWithin(
      { kind: "edit", rawInput: { command: "ls" }, locations: [{ path: root + "/a.txt" }] },
      root,
    ),
    false,
  );
  assert.equal(acpFileEditWithin({ kind: "edit", rawInput: {}, locations: [] }, root), false);
});

// --- Hermes windows hardline detection ---
test("hardline: shutdown/format/clear-disk/drive-root delete are caught", () => {
  assert.ok(detectWindowsHardline("Stop-Computer").length > 0);
  assert.ok(detectWindowsHardline("powershell -Command Clear-Disk 1").length > 0);
  assert.ok(detectWindowsHardline("format c:").length > 0);
  assert.ok(detectWindowsHardline("Remove-Item -Recurse C:\\").length > 0);
  assert.ok(detectWindowsHardline("rm -rf C:/").length > 0);
});

test("hardline: benign commands and quoted mentions are not caught", () => {
  assert.deepEqual(detectWindowsHardline("ls -la"), []);
  assert.deepEqual(detectWindowsHardline("git commit -m never-format"), []);
  assert.deepEqual(detectWindowsHardline("Remove-Item -Recurse C:\\build"), []);
});

test("whatif preview: real only when every guarded cmdlet previews", () => {
  assert.equal(whatifPreviewIsReal("Clear-Disk 1 -WhatIf"), true);
  assert.equal(whatifPreviewIsReal("Clear-Disk 1"), false);
  assert.equal(whatifPreviewIsReal("Clear-Disk 1 -WhatIf; Format-Volume C"), false);
});
