import assert from "node:assert/strict";
import test from "node:test";

import {
  AuditReconcileError,
  dispatchAuditReconcile,
  reconcile,
} from "./audit-reconcile.ts";

function approval(overrides = {}) {
  return {
    approval_id: "ap-1",
    run_id: "run-1",
    status: "approved",
    decided_by: "owner",
    decided_at: 123.5,
    kind: "workflow",
    events: {
      decided: [{
        event_id: "ev-1",
        seq: 7,
        event_hash: "abc",
        timestamp: 124,
        correlation_id: "run-1",
        decision: "approved",
      }],
      expired: [],
      requested: [{ event_id: "ev-0", seq: 6 }],
      card_created: [],
    },
    ...overrides,
  };
}

function params(overrides = {}) {
  return {
    approvals: { decided: [approval()], pending: [], expired: [] },
    chain_verify: { verified: true, events: 42 },
    chain_coverage: {
      tail_seq: 42,
      covered_through: 42,
      uncovered_events: 0,
      coverage_ratio: 1,
      checkpoint_count: 3,
    },
    ...overrides,
  };
}

test("clean decided approval reconciles to zero gaps", () => {
  const verdict = reconcile(params());
  assert.deepEqual(verdict.counts, { total: 0, critical: 0, warning: 0 });
  assert.deepEqual(verdict.totals, {
    decided: 1,
    pending: 0,
    expired: 0,
    checked: 1,
  });
  assert.equal(verdict.chain.verified, true);
});

test("missing, duplicate and mismatched decided events classify", () => {
  const missing = approval({ approval_id: "ap-m" });
  missing.events.decided = [];
  const dup = approval({ approval_id: "ap-d" });
  dup.events.decided = [
    { event_id: "e1", decision: "approved" },
    { event_id: "e2", decision: "rejected" },
  ];
  const verdict = reconcile(params({
    approvals: { decided: [missing, dup], pending: [], expired: [] },
  }));
  assert.deepEqual(
    verdict.gaps.map((gap) => [gap.severity, gap.kind]),
    [
      ["critical", "missing_decided_event"],
      ["warning", "duplicate_decided_events"],
      ["critical", "decision_mismatch"],
    ],
  );
  assert.match(verdict.gaps[2].message, /decision='rejected'/);
  assert.match(verdict.gaps[2].message, /状态库 'approved'/);
});

test("pending/expired orphans and creation gaps classify in order", () => {
  const pending = approval({
    approval_id: "ap-p",
    status: "pending",
    decided_by: null,
    decided_at: null,
    kind: "action_card",
  });
  pending.events.card_created = [];
  const expired = approval({
    approval_id: "ap-x",
    status: "expired",
    kind: "workflow",
    run_id: "",
  });
  expired.events.expired = [];
  const verdict = reconcile(params({
    approvals: { decided: [], pending: [pending], expired: [expired] },
  }));
  assert.deepEqual(
    verdict.gaps.map((gap) => gap.kind),
    [
      "orphan_decided_event",
      "missing_expired_event",
      "orphan_decided_event",
      "missing_card_created_event",
    ],
  );
  assert.equal(verdict.gaps[0].decision, null);
});

test("chain integrity and coverage holes are gaps, errors are noted", () => {
  const broken = reconcile(params({
    chain_verify: { verified: false, events: 9 },
    chain_coverage: {
      tail_seq: 9,
      covered_through: 4,
      uncovered_events: 5,
      coverage_ratio: 0.44,
      checkpoint_count: 2,
    },
  }));
  assert.deepEqual(
    broken.gaps.map((gap) => [gap.severity, gap.kind]),
    [
      ["critical", "chain_integrity_failed"],
      ["warning", "chain_coverage_gap"],
    ],
  );
  const fresh = reconcile(params({
    chain_coverage: {
      tail_seq: 9,
      covered_through: 0,
      uncovered_events: 9,
      coverage_ratio: 0,
      checkpoint_count: 0,
    },
  }));
  assert.equal(fresh.counts.total, 0);
  const errored = reconcile(params({
    chain_verify: { verified: null, events: null, error: "OSError: x" },
    chain_coverage: { error: "OSError: y" },
  }));
  assert.equal(errored.counts.total, 0);
  assert.equal(errored.chain.error, "OSError: x");
  assert.equal(errored.chain.coverage_error, "OSError: y");
});

test("space guard refuses cross-space claims and missing envelope", () => {
  assert.throws(
    () =>
      dispatchAuditReconcile({
        space_id: "global_legacy",
        method: "reconcile",
        params: { ...params(), space_id: "space-other" },
      }),
    (error) =>
      error instanceof AuditReconcileError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchAuditReconcile({
        space_id: "global_legacy",
        method: "reconcile",
        params: { ...params(), approval_space_id: "space-other" },
      }),
    /space/,
  );
  assert.throws(
    () => dispatchAuditReconcile({ method: "reconcile", params: params() }),
    (error) =>
      error instanceof AuditReconcileError &&
      error.reason === "space_missing",
  );
  const ok = dispatchAuditReconcile({
    space_id: "global_legacy",
    method: "reconcile",
    params: params(),
  });
  assert.equal(ok.counts.total, 0);
});
