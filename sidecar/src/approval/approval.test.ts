// Approval face in the single sidecar (ported coverage from the
// deleted stdio sidecar's engine.test.ts; dispatch is the IPC surface).
import assert from "node:assert/strict";
import test from "node:test";

import { ALWAYS_ASK_KINDS, validateSpaceContext } from "./approval.ts";
import { dispatchApproval } from "./dispatch.ts";
import { ComputerAsks, parseDesktopPresence } from "./computer-asks.ts";
import {
  answersAlone, permissionCommand, shellRequest,
} from "../security/permission-command.ts";
import { safetyFloorClears } from "./safety-floor-gate.ts";

test("space/approval dual guard in sidecar", () => {
  const base = { companyId: "co", spaceId: "s1", botId: "b1", leaseSpaceId: "s1", leaseCompanyId: "co", leaseBotId: "b1", backendKind: "sandbox" };
  assert.equal(validateSpaceContext(base).allowed, true);
  assert.equal(validateSpaceContext({ ...base, spaceId: "" }).reason, "space_missing");
  assert.equal(validateSpaceContext({ ...base, spaceId: "s2" }).reason, "cross_space");
  assert.equal(validateSpaceContext({ ...base, botId: "b2" }).reason, "not_lease_holder");
  assert.equal(validateSpaceContext({ ...base, backendKind: "local" }).reason, "space_desktop_disabled");
  assert.equal(validateSpaceContext({ ...base, backendKind: "local", spaceDesktopEnabled: true }).allowed, true);
  for (const kind of ["purchase", "login_fill", "sudo", "host_access"]) {
    assert.equal(validateSpaceContext({ ...base, kind }).reason, "always_ask", kind);
  }
  assert.deepEqual([...ALWAYS_ASK_KINDS].sort(), [
    "checkout", "credential_fill", "cross_space_access", "host_access",
    "host_device_access", "login_fill", "payment", "purchase", "sudo",
  ]);
});

test("approval dispatch: envelope space is authoritative", () => {
  const ok = dispatchApproval({
    space_id: "s1", method: "validate",
    params: { companyId: "co", botId: "b1", backendKind: "sandbox" },
  }) as { allowed: boolean };
  assert.equal(ok.allowed, true);
  const cross = dispatchApproval({
    space_id: "s1", method: "validate",
    params: { companyId: "co", spaceId: "s2", botId: "b1" },
  }) as { allowed: boolean; reason: string };
  assert.equal(cross.reason, "cross_space");
  assert.throws(
    () => dispatchApproval({ space_id: "s1", method: "nope", params: {} }),
    /unknown approval method/);
});

test("openmausbot permission-command + safety floor", () => {
  assert.deepEqual(permissionCommand("ls -la", "/tmp"), { command: "ls -la", cwd: "/tmp" });
  assert.equal(permissionCommand("ls", "relative"), undefined);
  assert.equal(shellRequest(["echo", "a b"], "/tmp").commandLine, "echo 'a b'");
  // dispatch binds the safety floor on
  const floor = dispatchApproval({
    space_id: "s1", method: "safety_floor", params: { command: "rm -rf /" },
  }) as { clears: boolean };
  assert.equal(floor.clears, false);
  assert.equal(safetyFloorClears("ls -la"), true);
  // Single permission-command copy: default floor is deny-all
  // (fail-closed seam pinned by security.test.ts); the approval
  // authority injects the real safety floor explicitly.
  assert.equal(answersAlone("ls -la"), false);
  assert.equal(answersAlone("rm -rf /", safetyFloorClears), false);
  assert.equal(answersAlone("ls -la", safetyFloorClears), true);
});

test("computer-asks presence validation + ask lifecycle", async () => {
  assert.equal(parseDesktopPresence({ name: "pc", platform: "win32", paused: false, screen: { ready: true, reason: null }, terminal: true, heard: -1, answers: [] })?.name, "pc");
  assert.equal(parseDesktopPresence({ name: "pc", platform: "win32", paused: false, screen: { ready: true, reason: null }, terminal: true, heard: -1, answers: [], extra: 1 }), null);
  const messages = new Map<string, { id: string; card?: Record<string, unknown> }>();
  let seq = 0;
  const asks = new ComputerAsks({
    store: {
      appendMessage: (_t: string, m: { card?: unknown }) => { const id = `m${++seq}`; messages.set(id, { id, card: m.card as Record<string, unknown> }); return { id }; },
      patchMessage: (_t: string, id: string, patch: { card?: unknown }) => { const cur = messages.get(id); if (!cur) return false; cur.card = patch.card as Record<string, unknown>; return true; },
      messagesFor: () => [...messages.values()],
      projectBotForTask: () => null,
      setTaskActivity: () => {},
      groupByThread: () => null,
    },
    online: () => [],
    known: () => [{ platform: "win32" }],
    carryOn: () => true,
  } as never);
  const reply = await asks.ask(
    { threadId: "t1", bot: { id: "b1", name: "Bot" }, need: "screen" } as never, 50);
  assert.equal(reply.state, "waiting");
  assert.equal(asks.reasonFor("screen"), "closed");
  asks.cancel("t1");
});
