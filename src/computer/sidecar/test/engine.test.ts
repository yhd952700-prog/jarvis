import assert from "node:assert/strict";
import test from "node:test";

import { ALWAYS_ASK_KINDS, validateSpaceContext } from "../src/approval.ts";
import {
  decideIdleSweep, decideTransition, decideWake, TRANSITIONS,
} from "../src/rakazo/computer-lifecycle.ts";
import {
  damageRecovery, failedProvision, failedReplacementState,
  needsWorkspaceRestore, provisionRollback,
} from "../src/rakazo/computer-recovery.ts";
import {
  EXECUTION_LEASE_MS, hasForeignExecutionLease,
  isAbandonedLifecycleClaim, isLiveSuspending, screenLeaseIdForRun,
} from "../src/rakazo/computer-execution-lease.ts";
import { canReleaseScreenLease, canTakeScreenLease, parseScreenLeaseId, screenLeaseId } from "../src/rakazo/screen-lease.ts";
import { RELEASED_CONTROL, stoppedComputer } from "../src/rakazo/computer-state.ts";
import { sandboxIdleMs, sleepDeferReason, SandboxRateLimitError, WorkspaceTooLargeError } from "../src/rakazo/computer-idle.ts";
import { ComputerAsks, parseDesktopPresence } from "../src/openmausbot/computer-asks.ts";
import { answersAlone, permissionCommand, shellRequest } from "../src/openmausbot/permission-command.ts";
import { bindSafetyFloor, safetyFloorClears } from "../src/openmausbot/safety-floor-gate.ts";
import { handleRequest } from "../src/server.ts";

bindSafetyFloor(() => ({ safetyFloor: { enabled: true } }));

test("transition table: legal and illegal, quarantined never wakes", () => {
  assert.equal(decideTransition("running", "suspended").allowed, true);
  assert.equal(decideTransition("suspended", "running").allowed, false);
  assert.equal(decideTransition("quarantined", "booting").allowed, false);
  assert.equal(decideTransition("quarantined", "replaced").allowed, true);
  assert.equal(decideTransition("replaced", "booting").allowed, false);
  assert.equal(decideTransition("bogus", "running").allowed, false);
  assert.deepEqual(TRANSITIONS.replaced, []);
});

test("wake paths", () => {
  assert.deepEqual(decideWake("suspended"), { allowed: true, path: ["booting", "running"] });
  assert.deepEqual(decideWake("running"), { allowed: true, path: [] });
  assert.equal(decideWake("quarantined").reason, "cannot_wake");
  assert.equal(decideWake("suspending").allowed, false);
});

test("idle sweep decision", () => {
  const now = 1_000_000;
  assert.deepEqual(decideIdleSweep([
    { computerId: "a", state: "running", lastActivityAtMs: now - 900_000 },
    { computerId: "b", state: "running", lastActivityAtMs: now - 1_000 },
    { computerId: "c", state: "suspended", lastActivityAtMs: 0 },
  ], 900_000, now), ["a"]);
});

test("rakazo recovery core verbatim semantics", () => {
  const ref = { id: "c", kind: "k", providerRef: null, fresh: true };
  assert.equal(damageRecovery({ homeRevisionAt: null, autoRecoveredAt: new Date(10) }, ref), "quarantine");
  assert.equal(damageRecovery({ homeRevisionAt: new Date(20), autoRecoveredAt: new Date(10) }, ref), "destroy");
  assert.equal(damageRecovery({ homeRevisionAt: null, autoRecoveredAt: null }, { ...ref, fresh: false }), "stop");
  assert.equal(provisionRollback(undefined, false, true), undefined);
  assert.equal(provisionRollback({ ...ref, fresh: false }, true, false), undefined);
  assert.equal(provisionRollback({ ...ref, fresh: false }, true, true)?.id, "c");
  assert.equal(failedReplacementState("running", "stopped", false), undefined);
  assert.equal(failedReplacementState("quarantined", "saving", false), "quarantined");
  assert.equal(needsWorkspaceRestore({ providerRef: "p", kind: "k", restorePending: false }, { ...ref, providerRef: "p", kind: "k", fresh: false }, false), false);
  const failed = failedProvision(
    { state: "running", providerRef: "p", kind: "k", restorePending: false },
    { provisioned: undefined, reconnecting: false, pendingRevoke: false, incomplete: false, damaged: true, unsafeStop: false, rollbackFailed: false, reclaimed: false });
  assert.equal(failed.data.state, "quarantined");
  assert.equal(failed.releaseControl, true);
});

test("execution lease timing/fencing", () => {
  assert.equal(EXECUTION_LEASE_MS, 300_000);
  assert.equal(isAbandonedLifecycleClaim(null, 10 ** 12), false);
  assert.equal(isAbandonedLifecycleClaim(new Date(0), 301_000), true);
  assert.equal(isLiveSuspending({ state: "suspending", updatedAt: new Date() }), true);
  assert.equal(screenLeaseIdForRun(null, "run1", 3), "run1:3");
  assert.equal(screenLeaseId("r", 2), "r:2");
  assert.deepEqual(parseScreenLeaseId("r:2"), { ownerId: "r", fence: 2 });
  assert.equal(canTakeScreenLease("r:1", "r:2"), true);
  assert.equal(canReleaseScreenLease("r:2", "r:1"), false);
  assert.equal(hasForeignExecutionLease(
    [{ computerId: "c", botId: "other", expiresAtMs: 200 }], "c", "me", 100), true);
  assert.equal(hasForeignExecutionLease(
    [{ computerId: "c", botId: "me", expiresAtMs: 200 }], "c", "me", 100), false);
});

test("computer-state + idle classification", () => {
  assert.equal(RELEASED_CONTROL.controlHolder, "none");
  assert.equal(stoppedComputer({ machine: "gone", control: "release" }).providerRef, null);
  assert.equal(sandboxIdleMs(), 600_000);
  assert.equal(sleepDeferReason(new SandboxRateLimitError()), "rate_limited");
  assert.equal(sleepDeferReason(new WorkspaceTooLargeError("files")), "too_many_files");
  assert.equal(sleepDeferReason(new Error("x")), undefined);
});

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

test("openmausbot permission-command + safety floor", () => {
  assert.deepEqual(permissionCommand("ls -la", "/tmp"), { command: "ls -la", cwd: "/tmp" });
  assert.equal(permissionCommand("ls", "relative"), undefined);
  assert.equal(shellRequest(["echo", "a b"], "/tmp").commandLine, "echo 'a b'");
  assert.equal(safetyFloorClears("ls -la"), true);
  assert.equal(safetyFloorClears("rm -rf /"), false);
  assert.equal(answersAlone("rm -rf /"), false);
  assert.equal(answersAlone("ls -la"), true);
});

test("computer-asks presence validation + ask lifecycle", async () => {
  assert.equal(parseDesktopPresence({ name: "pc", platform: "win32", paused: false, screen: { ready: true, reason: null }, terminal: true, heard: -1, answers: [] })?.name, "pc");
  assert.equal(parseDesktopPresence({ name: "pc", platform: "win32", paused: false, screen: { ready: true, reason: null }, terminal: true, heard: -1, answers: [], extra: 1 }), null);
  const messages = new Map<string, { id: string; card?: Record<string, unknown> }>();
  let seq = 0;
  const asks = new ComputerAsks({
    store: {
      appendMessage: (_t, m) => { const id = `m${++seq}`; messages.set(id, { id, card: m.card as Record<string, unknown> }); return { id }; },
      patchMessage: (_t, id, patch) => { const cur = messages.get(id); if (!cur) return false; cur.card = patch.card as Record<string, unknown>; return true; },
      messagesFor: () => [...messages.values()],
      projectBotForTask: () => null,
      setTaskActivity: () => {},
      groupByThread: () => null,
    },
    online: () => [],
    known: () => [{ platform: "win32" }],
    carryOn: () => true,
  });
  const reply = await asks.ask(
    { threadId: "t1", bot: { id: "b1", name: "Bot" }, need: "screen" }, 50);
  assert.equal(reply.state, "waiting");
  assert.equal(asks.reasonFor("screen"), "closed");
  asks.cancel("t1");
});

test("json-rpc surface: health, guarded transition, unknown method", () => {
  const health = handleRequest({ id: 1, method: "sidecar.health", params: {} });
  assert.equal((health.result as { ok: boolean }).ok, true);
  const denied = handleRequest({ id: 2, method: "computer.transition", params: { from: "running", to: "stopped" } });
  assert.equal((denied.error as { data: { reason: string } }).data.reason, "space_missing");
  const cross = handleRequest({ id: 3, method: "computer.transition", params: {
    companyId: "co", spaceId: "s2", botId: "b1", leaseSpaceId: "s1",
    from: "running", to: "stopped" } });
  assert.equal((cross.error as { data: { reason: string } }).data.reason, "cross_space");
  const unknown = handleRequest({ id: 4, method: "nope", params: {} });
  assert.equal((unknown.error as { code: number }).code, -32601);
});
