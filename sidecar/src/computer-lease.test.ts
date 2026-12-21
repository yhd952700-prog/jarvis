/**
 * Lease decision core negative tests (dual-engine shard A, 2026-12-19).
 * Run: node --test sidecar/src/computer-lease.test.ts
 * Semantics adapted from Rakazo computer-execution-lease.ts @ 1cf4ae3
 * (Apache-2.0): fence/expiry/claim/heldBy; JARVIS Space/switch verdicts.
 */
import assert from "node:assert/strict";
import { test } from "node:test";
import {
  decideAcquire,
  decideAction,
  decideRenew,
  dispatchComputerLease,
  heldByNobodyElse,
  type LeaseSnapshot,
} from "./computer-lease.ts";

const NOW = 1_000_000;
const lease = (over: Partial<LeaseSnapshot> = {}): LeaseSnapshot => ({
  computer_id: "pc-1",
  company_id: "co1",
  space_id: "space-a",
  bot_id: "bot1",
  backend_kind: "sandbox",
  state: "running",
  lease_expires_at_ms: NOW + 60_000,
  fence: 3,
  updated_at_ms: NOW,
  last_activity_at_ms: NOW,
  ...over,
});
const acquire = (over: Record<string, unknown> = {}) =>
  decideAcquire({
    space_id: "space-a",
    company_id: "co1",
    bot_id: "bot2",
    backend_kind: "sandbox",
    computer_id: "pc-1",
    switch: false,
    now_ms: NOW,
    desktop_enabled: false,
    existing: lease(),
    space_leases: [lease()],
    ...over,
  } as never);

test("negative: expired lease action and renewal are refused", () => {
  const expired = lease({ lease_expires_at_ms: NOW - 1 });
  assert.equal(
    decideAction({ space_id: "space-a", bot_id: "bot1", now_ms: NOW, desktop_enabled: false, lease: expired }).allowed,
    false,
  );
  const renew = decideRenew({ space_id: "space-a", bot_id: "bot1", now_ms: NOW, lease: expired });
  assert.deepEqual([renew.allowed, !renew.allowed && renew.reason], [false, "lease_expired"]);
});

test("negative: stale fence is refused after re-acquire", () => {
  const verdict = decideAction({
    space_id: "space-a", bot_id: "bot1", fence: 2, now_ms: NOW,
    desktop_enabled: false, lease: lease({ fence: 3 }),
  });
  assert.deepEqual([verdict.allowed, !verdict.allowed && verdict.reason], [false, "stale_fence"]);
  assert.equal(
    decideAction({ space_id: "space-a", bot_id: "bot1", fence: 3, now_ms: NOW, desktop_enabled: false, lease: lease() }).allowed,
    true,
  );
});

test("renewal before expiry extends past the old expiry (does not expire)", () => {
  const verdict = decideRenew({
    space_id: "space-a", bot_id: "bot1", now_ms: NOW, ttl_ms: 300_000, lease: lease(),
  });
  assert.equal(verdict.allowed, true);
  if (verdict.allowed) assert.equal(verdict.lease_expires_at_ms, NOW + 300_000);
});

test("negative: foreign live lease and fresh booting claim refuse claim", () => {
  const busy = acquire();
  assert.deepEqual([busy.allowed, !busy.allowed && busy.reason], [false, "computer_busy"]);
  // Lease row expired but booting claim is fresh: still not stealable.
  const claim = lease({ state: "booting", lease_expires_at_ms: NOW - 1, updated_at_ms: NOW - 1_000 });
  const refused = acquire({ existing: claim, space_leases: [claim] });
  assert.deepEqual([refused.allowed, !refused.allowed && refused.reason], [false, "computer_busy"]);
  // Abandoned claim (older than one TTL) may be reclaimed, fence bumps.
  const stale = lease({ state: "booting", lease_expires_at_ms: NOW - 1, updated_at_ms: NOW - 300_000 });
  const taken = acquire({ existing: stale, space_leases: [stale] });
  assert.equal(taken.allowed, true);
  if (taken.allowed) assert.equal(taken.fence, 4);
});

test("heldByNobodyElse: own run+fence passes, foreign live lease blocks", () => {
  const rows = [{ space_id: "space-a", computerId: "pc-1", botId: "bot1", runId: "run-1", fence: 3, expiresAtMs: NOW + 1_000 }];
  const query = { space_id: "space-a", computerId: "pc-1", nowMs: NOW };
  assert.equal(heldByNobodyElse(rows, { runId: "run-1", fence: 3 }, query), true);
  assert.equal(heldByNobodyElse(rows, { runId: "run-1", fence: 2 }, query), false);
  assert.equal(heldByNobodyElse(rows, null, query), false);
});

test("dispatch: missing space throws, spaceless pure ops answer", () => {
  assert.throws(
    () => dispatchComputerLease({ method: "lease_action", space_id: "", params: {} }),
    /space_id is required/,
  );
  assert.deepEqual(
    dispatchComputerLease({ method: "lease_abandoned_claim", params: { updated_at_ms: null, now_ms: NOW } }),
    { allowed: true, abandoned: false },
  );
});
