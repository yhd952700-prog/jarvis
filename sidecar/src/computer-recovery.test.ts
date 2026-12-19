/**
 * Real-run tests for the ported Rakazo computer recovery/lease core.
 * Run: node --test sidecar/src/computer-recovery.test.ts  (Node 24, no build)
 * Upstream transition cases adapted from Rakazo
 * computer-recovery-transitions.test.ts @ 1cf4ae3 (Apache-2.0); Space and
 * illegal-transition negatives are JARVIS additions. No mocks: every case
 * calls the real functions / real dispatch.
 */
import assert from "node:assert/strict";
import { test } from "node:test";
import {
  CrossSpaceError,
  EXECUTION_LEASE_MS,
  IllegalTransitionError,
  MissingSpaceError,
  assertComputerTransition,
  damageRecovery,
  dispatchComputerRecovery,
  failedProvision,
  failedReplacementState,
  hasForeignExecutionLease,
  heldByNobodyElse,
  isAbandonedLifecycleClaim,
  isLiveSuspending,
  leaseRenewalExpiry,
  needsWorkspaceRestore,
  provisionRollback,
  releasedLease,
} from "./computer-recovery.ts";

const SPACE = "space-a";
const ref = { providerRef: "machine", kind: "fake", space_id: SPACE };
const existing = { ...ref, state: "running", restorePending: false };
const reconnect = {
  provisioned: ref,
  reconnecting: true,
  pendingRevoke: false,
  incomplete: false,
  damaged: false,
  unsafeStop: false,
  rollbackFailed: false,
  reclaimed: false,
};

test("damageRecovery requires a strictly newer save (upstream case)", () => {
  const autoRecoveredAt = new Date(10);
  for (const homeRevisionAt of [null, new Date(9), new Date(10)]) {
    assert.equal(
      damageRecovery({ autoRecoveredAt, homeRevisionAt }, { ...ref, fresh: true }),
      "quarantine",
    );
  }
  const saved = { autoRecoveredAt, homeRevisionAt: new Date(11) };
  assert.equal(damageRecovery(saved, ref), "stop");
  assert.equal(damageRecovery(saved, { ...ref, fresh: true }), "destroy");
  assert.equal(
    damageRecovery({ autoRecoveredAt: null, homeRevisionAt: null }, ref),
    "stop",
  );
});

test("failedProvision keeps control fenced when stopping a damaged reconnect fails", () => {
  const failure = failedProvision(existing, { ...reconnect, damaged: true, rollbackFailed: true });
  assert.deepEqual(failure.data, { state: "quarantined", restorePending: true });
  assert.equal(failure.releaseControl, false);
  assert.equal(failure.kept, undefined);
});

test("failedProvision quarantines an unsafe reconnect; damaged releases control", () => {
  const unsafe = failedProvision({ ...existing, restorePending: true }, { ...reconnect, unsafeStop: true });
  assert.deepEqual(unsafe.data, { state: "quarantined" });
  const damaged = failedProvision(existing, { ...reconnect, damaged: true });
  assert.equal(damaged.data.state, "quarantined");
  assert.equal(damaged.releaseControl, true);
  assert.equal(damaged.data.controlHolder, "none");
  assert.equal(damaged.data.controlLeaseId, null);
  assert.equal(damaged.data.restorePending, true);
});

test("failedProvision retains restore requirement after reclaim rollback failure", () => {
  const failure = failedProvision(
    { ...existing, state: "booting" },
    { ...reconnect, reconnecting: false, reclaimed: true, rollbackFailed: true },
  );
  assert.equal(failure.kept, ref);
  assert.equal(failure.data.state, "error");
  assert.equal(failure.data.restorePending, true);
});

test("failedProvision pending-revoke returns same guest to sleep; clean reconnect runs", () => {
  const sleeping = { ...existing, state: "suspended" };
  const revoked = failedProvision(sleeping, {
    ...reconnect,
    reconnecting: false,
    pendingRevoke: true,
  });
  assert.equal(revoked.data.state, "suspended");
  const clean = failedProvision(existing, reconnect);
  assert.equal(clean.data.state, "running");
});

test("provisionRollback and needsWorkspaceRestore follow upstream ownership rules", () => {
  assert.equal(provisionRollback(undefined, false, false), undefined);
  assert.equal(provisionRollback(ref, true, false), undefined);
  assert.equal(provisionRollback(ref, true, true), ref);
  assert.equal(provisionRollback({ ...ref, fresh: true }, true, false)?.fresh, true);
  assert.equal(needsWorkspaceRestore(existing, ref, false), false);
  assert.equal(needsWorkspaceRestore(existing, ref, true), true);
  assert.equal(needsWorkspaceRestore(existing, { ...ref, fresh: true }, false), true);
  assert.equal(
    needsWorkspaceRestore({ ...existing, providerRef: "other" }, ref, false),
    true,
  );
});

test("failedReplacementState preserves isolation only until the stop commits", () => {
  assert.equal(failedReplacementState("quarantined", "recreating", false), "quarantined");
  assert.equal(failedReplacementState("quarantined", "stopped", false), undefined);
  assert.equal(failedReplacementState("suspended", "saving", true), "suspended");
  assert.equal(failedReplacementState("running", "saving", false), "running");
  assert.equal(failedReplacementState("running", "recreating", false), "error");
});

test("lease expiry: abandoned claim boundary and live suspending fail-closed", () => {
  const now = 1_000_000;
  assert.equal(isAbandonedLifecycleClaim(new Date(now - EXECUTION_LEASE_MS), now), true);
  assert.equal(isAbandonedLifecycleClaim(new Date(now - EXECUTION_LEASE_MS + 1), now), false);
  assert.equal(isAbandonedLifecycleClaim(null, now), false);
  assert.equal(isAbandonedLifecycleClaim(undefined, now), false);
  assert.equal(isLiveSuspending({ state: "suspending", updatedAt: new Date() }), true);
  assert.equal(isLiveSuspending({ state: "running", updatedAt: new Date() }), false);
});

const lease = {
  space_id: SPACE,
  computerId: "pc-1",
  botId: "bot-1",
  runId: "run-1",
  fence: 3,
  expiresAtMs: 2_000,
};

test("lease predicates: foreign live lease, own lease, expired lease", () => {
  const query = { space_id: SPACE, computerId: "pc-1", botId: "bot-2", nowMs: 1_000 };
  assert.equal(hasForeignExecutionLease([lease], query), true);
  assert.equal(hasForeignExecutionLease([lease], { ...query, botId: "bot-1" }), false);
  assert.equal(hasForeignExecutionLease([lease], { ...query, nowMs: 2_000 }), false);
  assert.equal(heldByNobodyElse([lease], { runId: "run-1", fence: 3 }, query), true);
  assert.equal(heldByNobodyElse([lease], { runId: "run-1", fence: 2 }, query), false);
  assert.equal(heldByNobodyElse([lease], null, query), false);
  assert.equal(heldByNobodyElse([lease], null, { ...query, nowMs: 2_500 }), true);
});

test("lease renewal never resurrects an expired lease; release keeps fence tombstone", () => {
  assert.equal(leaseRenewalExpiry(lease, 1_000), 1_000 + EXECUTION_LEASE_MS);
  assert.equal(leaseRenewalExpiry(lease, 2_000), null);
  assert.equal(leaseRenewalExpiry(lease, 3_000), null);
  assert.equal(leaseRenewalExpiry(lease, 1_000, true), 1_000 + 24 * 60 * 60_000);
  const released = releasedLease(lease, 1_500);
  assert.equal(released.expiresAtMs, 1_500);
  assert.equal(released.fence, 3);
});

test("negative: cross-Space computer, lease, and missing space_id are refused", () => {
  assert.throws(
    () =>
      assertComputerTransition({
        space_id: SPACE,
        computer_space_id: "space-b",
        from: "running",
        to: "stopped",
      }),
    CrossSpaceError,
  );
  assert.throws(
    () =>
      hasForeignExecutionLease([{ ...lease, space_id: "space-b" }], {
        space_id: SPACE,
        computerId: "pc-1",
        botId: "bot-2",
        nowMs: 1_000,
      }),
    CrossSpaceError,
  );
  assert.throws(
    () => dispatchComputerRecovery({ method: "assert_transition", space_id: "", params: {} }),
    MissingSpaceError,
  );
  assert.throws(
    () =>
      dispatchComputerRecovery({
        method: "failed_provision",
        space_id: SPACE,
        params: {
          existing: { ...existing, space_id: "space-b" },
          input: { ...reconnect, provisioned: ref },
        },
      }),
    CrossSpaceError,
  );
});

test("negative: illegal and unknown transitions are refused, legal ones pass", () => {
  assert.deepEqual(
    assertComputerTransition({ space_id: SPACE, from: "booting", to: "running" }),
    { space_id: SPACE, from: "booting", to: "running" },
  );
  assert.throws(
    () => assertComputerTransition({ space_id: SPACE, from: "stopped", to: "running" }),
    IllegalTransitionError,
  );
  assert.throws(
    () => assertComputerTransition({ space_id: SPACE, from: "suspended", to: "running" }),
    IllegalTransitionError,
  );
  assert.throws(
    () => assertComputerTransition({ space_id: SPACE, from: "running", to: "melted" }),
    IllegalTransitionError,
  );
});

test("dispatch contract: wire shapes, epoch-ms dates, unknown method", () => {
  assert.deepEqual(
    dispatchComputerRecovery({
      method: "damage_recovery",
      space_id: SPACE,
      params: {
        computer: { homeRevisionAtMs: 11, autoRecoveredAtMs: 10, space_id: SPACE },
        ref: { ...ref, fresh: true },
      },
    }),
    { decision: "destroy" },
  );
  assert.deepEqual(
    dispatchComputerRecovery({
      method: "lease_check",
      space_id: SPACE,
      params: { leases: [lease], computerId: "pc-1", botId: "bot-2", nowMs: 1_000, own: null },
    }),
    { hasForeignLease: true, heldByNobodyElse: false },
  );
  assert.deepEqual(
    dispatchComputerRecovery({
      method: "failed_replacement_state",
      space_id: SPACE,
      params: { previous: "quarantined", phase: "stopped", retained: false },
    }),
    { state: null },
  );
  assert.throws(
    () => dispatchComputerRecovery({ method: "nope", space_id: SPACE, params: {} }),
    /unknown computer recovery method/,
  );
});
