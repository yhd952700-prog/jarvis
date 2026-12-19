/**
 * Real-run tests for the ported Rakazo computer idle/wake core.
 * Run: node --test sidecar/src/computer-idle.test.ts  (Node 24, no build)
 * Threshold/hold cases follow Rakazo computer-idle.ts @ 1cf4ae3
 * (Apache-2.0); Space and illegal-wake negatives are JARVIS additions.
 * No mocks: every case calls the real functions / real dispatch.
 */
import assert from "node:assert/strict";
import { test } from "node:test";
import {
  ABANDONED_SUSPEND_CLAIM_MS,
  DEFAULT_COMPUTER_MAX_ACTIVE_MS,
  DEFAULT_SANDBOX_IDLE_MS,
  computerIdleSleepEnabled,
  computerMaxActiveMs,
  controlAfterPause,
  dispatchComputerIdle,
  idleSleepDecision,
  mayNeedSleep,
  parkedControlWhere,
  routineSleepNotAfterMs,
  sandboxIdleMs,
  sleepCheckAtMs,
  sleepDeferReason,
  stoppedComputer,
  unbilledComputerMaxActiveMs,
  wakeDecision,
} from "./computer-idle.ts";
import type { IdleComputerSnapshot } from "./computer-idle.ts";

const SPACE = "space-a";
const NOW = 1_700_000_000_000;
const base: IdleComputerSnapshot = {
  state: "running",
  providerRef: "machine",
  kind: "fake",
  space_id: SPACE,
  updatedAtMs: NOW,
  runningSinceMs: NOW,
  runsOnUserMachine: false,
  billsWhileRunning: true,
  activeControl: false,
  allowanceUsed: false,
  holdingRunStatus: null,
  takeoverGraceEndsAtMs: null,
  backgroundWork: "idle",
  codingAgentActive: false,
};

test("upstream defaults and env parser floors", () => {
  assert.equal(sandboxIdleMs({}), DEFAULT_SANDBOX_IDLE_MS);
  assert.equal(sandboxIdleMs({ SANDBOX_IDLE_MS: "1000" }), DEFAULT_SANDBOX_IDLE_MS);
  assert.equal(sandboxIdleMs({ SANDBOX_IDLE_MS: "60000" }), 60_000);
  assert.equal(computerIdleSleepEnabled({ SANDBOX_IDLE_MS: "0" }), false);
  assert.equal(computerMaxActiveMs({}), DEFAULT_COMPUTER_MAX_ACTIVE_MS);
  assert.equal(computerMaxActiveMs({ COMPUTER_MAX_ACTIVE_MS: "0" }), 0);
  assert.equal(computerMaxActiveMs({ COMPUTER_MAX_ACTIVE_MS: "1000" }), DEFAULT_COMPUTER_MAX_ACTIVE_MS);
  assert.equal(unbilledComputerMaxActiveMs({}), 0);
  assert.equal(unbilledComputerMaxActiveMs({ COMPUTER_MAX_ACTIVE_UNBILLED_MS: "120000" }), 120_000);
  // Routine sleep is capped by the interactive idle timeout.
  assert.equal(routineSleepNotAfterMs(NOW, {}), NOW + 60_000);
  assert.equal(
    routineSleepNotAfterMs(NOW, { SANDBOX_IDLE_MS: "30000", ROUTINE_SANDBOX_IDLE_MS: "600000" }),
    NOW + 30_000,
  );
});

test("schedule timing clamps notAfter/notBefore like upstream", () => {
  assert.equal(sleepCheckAtMs(NOW, {}), NOW + DEFAULT_SANDBOX_IDLE_MS);
  assert.equal(sleepCheckAtMs(NOW, {}, NOW + 1_000), NOW + 1_000);
  assert.equal(sleepCheckAtMs(NOW, {}, null, NOW + 999_999), NOW + 999_999);
});

test("mayNeedSleep: running, or abandoned suspend claim only", () => {
  assert.equal(mayNeedSleep({ state: "running", updatedAtMs: NOW }, NOW), true);
  assert.equal(mayNeedSleep({ state: "suspended", updatedAtMs: NOW }, NOW), false);
  assert.equal(
    mayNeedSleep({ state: "suspending", updatedAtMs: NOW - ABANDONED_SUSPEND_CLAIM_MS }, NOW),
    true,
  );
  assert.equal(mayNeedSleep({ state: "suspending", updatedAtMs: NOW }, NOW), false);
});

test("idle decision skips disabled / no ref / native / not-running", () => {
  assert.equal(idleSleepDecision(base, NOW, { SANDBOX_IDLE_MS: "0" }).reason, "disabled");
  assert.equal(idleSleepDecision({ ...base, providerRef: null }, NOW, {}).reason, "no_provider_ref");
  assert.equal(
    idleSleepDecision({ ...base, runsOnUserMachine: true }, NOW, {}).reason,
    "runs_on_user_machine",
  );
  assert.equal(
    idleSleepDecision({ ...base, state: "stopped" }, NOW, {}).reason,
    "not_may_need_sleep",
  );
});

test("idle decision sleeps when nothing holds", () => {
  const decision = idleSleepDecision(base, NOW, {});
  assert.equal(decision.action, "sleep");
  assert.equal(decision.limitReached, false);
});

test("executing run and takeover holds; allowance spent holds nothing", () => {
  assert.equal(
    idleSleepDecision({ ...base, holdingRunStatus: "running" }, NOW, {}).reason,
    "computer_run",
  );
  assert.equal(
    idleSleepDecision({ ...base, holdingRunStatus: "waiting_takeover" }, NOW, {}).reason,
    "takeover",
  );
  const spent = idleSleepDecision(
    { ...base, allowanceUsed: true, holdingRunStatus: "running", backgroundWork: "active" },
    NOW,
    {},
  );
  assert.equal(spent.action, "sleep");
  assert.equal(spent.limitReached, true);
});

test("takeover grace only for unbilled, without active control", () => {
  const grace = { ...base, billsWhileRunning: false, takeoverGraceEndsAtMs: NOW + 5_000 };
  const held = idleSleepDecision(grace, NOW, {});
  assert.equal(held.reason, "takeover");
  assert.equal(held.nextCheckAtMs, NOW + 5_000);
  // Billed computers get no grace.
  assert.equal(
    idleSleepDecision({ ...grace, billsWhileRunning: true }, NOW, {}).action,
    "sleep",
  );
  assert.equal(
    idleSleepDecision({ ...grace, activeControl: true }, NOW, {}).action,
    "sleep",
  );
});

test("background work holds until its cap; coding agent still holds past it", () => {
  const capped = {
    ...base,
    runningSinceMs: NOW - 31 * 60_000,
    backgroundWork: "active" as const,
  };
  // Past the 30m background cap, background work alone no longer holds.
  assert.equal(idleSleepDecision(capped, NOW, {}).action, "sleep");
  assert.equal(
    idleSleepDecision({ ...capped, codingAgentActive: true }, NOW, {}).reason,
    "coding_agent",
  );
  assert.equal(
    idleSleepDecision({ ...base, backgroundWork: "unknown" }, NOW, {}).reason,
    "background_work_unknown",
  );
});

test("active limit: billed cap, unbilled off by default", () => {
  const old = { ...base, runningSinceMs: NOW - DEFAULT_COMPUTER_MAX_ACTIVE_MS };
  assert.equal(idleSleepDecision(old, NOW, {}).limitReached, true);
  const unbilled = { ...old, billsWhileRunning: false };
  assert.equal(idleSleepDecision(unbilled, NOW, {}).limitReached, false);
  assert.equal(
    idleSleepDecision(unbilled, NOW, { COMPUTER_MAX_ACTIVE_UNBILLED_MS: "60000" }).limitReached,
    true,
  );
});

test("sleepDeferReason keeps upstream ordering over error kinds", () => {
  assert.equal(sleepDeferReason("rate_limited"), "rate_limited");
  assert.equal(sleepDeferReason("workspace_too_large", "bytes"), "too_large");
  assert.equal(sleepDeferReason("workspace_too_large", "files"), "too_many_files");
  assert.equal(sleepDeferReason("home_save_conflict"), "saved_elsewhere");
  assert.equal(sleepDeferReason("browser_still_running"), "browser_running");
  assert.equal(sleepDeferReason("something_else"), null);
});

test("computer-state fields: stopped / pause / parked", () => {
  assert.deepEqual(stoppedComputer({ machine: "kept", control: "keep" }), {
    state: "stopped",
    runningSinceMs: null,
  });
  const gone = stoppedComputer({ machine: "gone", control: "release" });
  assert.equal(gone.providerRef, null);
  assert.equal(gone.controlHolder, "none");
  assert.deepEqual(controlAfterPause("lease-1"), {
    controlHolder: "none",
    controlLeaseExpiresAtMs: 0,
  });
  assert.equal(controlAfterPause(null).controlLeaseId, null);
  assert.deepEqual(parkedControlWhere({ botId: "bot1", leaseId: "lease-1" }), {
    controlHolder: "none",
    controlBotId: "bot1",
    controlLeaseId: "lease-1",
  });
});

test("wake: stopped/suspended/error boot, running is a no-op", () => {
  for (const state of ["stopped", "suspended", "error"]) {
    const decision = wakeDecision({ space_id: SPACE, state, startSize: "large", trial: true });
    assert.equal(decision.action, "boot");
    assert.equal(decision.startSize, "large");
    assert.equal(decision.trial, true);
  }
  assert.equal(wakeDecision({ space_id: SPACE, state: "running" }).action, "already_running");
});

test("negative: illegal wake states are refused, never woken", () => {
  for (const state of ["quarantined", "suspending", "booting", "replaced", "bogus"]) {
    assert.throws(
      () => wakeDecision({ space_id: SPACE, state }),
      (error: Error) => error.name === "IllegalTransitionError",
      state,
    );
  }
});

test("negative: missing or cross Space is refused fail-closed", () => {
  assert.throws(
    () => dispatchComputerIdle({ method: "idle_config", space_id: "", params: {} }),
    (error: Error) => error.name === "MissingSpaceError",
  );
  assert.throws(
    () =>
      dispatchComputerIdle({
        method: "sleep_decision",
        space_id: SPACE,
        params: { computer: { ...base, space_id: "space-b" }, env: {}, nowMs: NOW },
      }),
    (error: Error) => error.name === "CrossSpaceError",
  );
  assert.throws(
    () =>
      dispatchComputerIdle({
        method: "wake_decision",
        space_id: SPACE,
        params: { state: "suspended", computer_space_id: "space-b" },
      }),
    (error: Error) => error.name === "CrossSpaceError",
  );
});

test("dispatch round-trips sleep and wake decisions", () => {
  const sleep = dispatchComputerIdle({
    method: "sleep_decision",
    space_id: SPACE,
    params: { computer: base, env: {}, nowMs: NOW },
  }) as { action: string };
  assert.equal(sleep.action, "sleep");
  const wake = dispatchComputerIdle({
    method: "wake_decision",
    space_id: SPACE,
    params: { state: "suspended", computer_space_id: SPACE },
  }) as { action: string };
  assert.equal(wake.action, "boot");
  assert.throws(() =>
    dispatchComputerIdle({ method: "nope", space_id: SPACE, params: {} }),
  );
});

test("sweep due-ness: last activity inside idle window holds", () => {
  const notDue = idleSleepDecision({ ...base, lastActivityAtMs: NOW - 1_000 }, NOW, {});
  assert.equal(notDue.reason, "idle_not_due");
  assert.equal(notDue.nextCheckAtMs, NOW - 1_000 + DEFAULT_SANDBOX_IDLE_MS);
  const due = idleSleepDecision(
    { ...base, lastActivityAtMs: NOW - DEFAULT_SANDBOX_IDLE_MS },
    NOW,
    {},
  );
  assert.equal(due.action, "sleep");
});
