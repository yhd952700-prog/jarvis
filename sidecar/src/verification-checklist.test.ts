import assert from "node:assert/strict";
import test from "node:test";

import {
  VerificationChecklistCoreError,
  dispatchVerificationChecklist,
} from "./verification-checklist.ts";

const call = (params: Record<string, unknown>) =>
  dispatchVerificationChecklist({
    space_id: "global_legacy",
    method: "checklist",
    params,
  }) as any;

const fact = (v: unknown) =>
  v === null || v === undefined
    ? { truthy: false, kind: "none", num: null, codepoints: [] }
    : typeof v === "number"
      ? { truthy: v !== 0, kind: "num", num: v, codepoints: [] }
      : { truthy: Boolean(v), kind: "other", num: null, codepoints: [] };

const base = (over: Record<string, unknown> = {}) => ({
  run_status: "completed",
  run_finished: fact(100),
  run_updated: fact(90),
  steps: [
    { status: "completed", finished: fact(50), updated: fact(40) },
    { status: "completed", finished: fact(60), updated: fact(40) },
  ],
  approvals: [
    { status: "approved", decided: fact(70), updated: fact(65) },
  ],
  terminal_statuses: ["approved", "rejected", "expired", "superseded", "invalidated"],
  event_actions: ["workflow.run", "verification.checklist.manual_check"],
  audit_total_count: 5,
  chain_state: "ok",
  chain_total_events: 9,
  manual_events: [{ item_id: "teach_record", event_index: 1 }],
  ...over,
});

test("all evidence passed, manual only fills pending teach/test", () => {
  const out = call(base());
  assert.deepEqual(
    out.items.map((i: any) => i.status),
    ["passed", "passed", "passed", "passed", "passed", "passed", "pending"],
  );
  assert.equal(out.items[5].evidence_kind, "manual");
  assert.equal(out.items[5].manual_event_index, 1);
  assert.equal(out.items[2].audit_total, 4); // 5 - 2 events + 1 real
  assert.equal(out.items[2].first_real_index, 0);
  assert.deepEqual(out.summary, { total: 7, passed: 6, failed: 0, pending: 1 });
  assert.equal(out.items[0].check_action, "already_checked");
  assert.equal(out.items[6].check_action, "proceed");
});

test("failed evidence cannot be manual-overridden; chain error blocks manual", () => {
  const out = call(base({
    run_status: "failed",
    steps: [{ status: "failed", finished: fact(0), updated: fact(0) }],
    chain_state: "error",
    manual_events: [
      { item_id: "run_completed", event_index: 1 },
      { item_id: "audit_chain_intact", event_index: 1 },
      { item_id: "bogus_item", event_index: 1 },
    ],
  }));
  assert.equal(out.items[0].status, "failed");
  assert.equal(out.items[0].check_action, "failed_conflict");
  assert.equal(out.items[1].status, "failed");
  assert.deepEqual(out.items[1].bad_indices, [0]);
  // verify-error pending skips manual override (deleted Python quirk)
  assert.equal(out.items[3].status, "pending");
  assert.equal(out.items[3].evidence_kind, "chain_error");
});

test("empty steps/approvals/events stay pending, latest manual wins", () => {
  const out = call(base({
    run_status: "running",
    steps: [],
    approvals: [{ status: "pending", decided: fact(null), updated: fact(3) }],
    event_actions: [null, "verification.checklist.manual_check",
      "verification.checklist.manual_check"],
    audit_total_count: 0,
    chain_state: "not_run",
    manual_events: [
      { item_id: "test_results", event_index: 1 },
      { item_id: "test_results", event_index: 2 },
    ],
  }));
  assert.deepEqual(
    out.items.map((i: any) => i.status),
    // null action (non-dict details) is a real event: audit trail passed
    ["pending", "pending", "passed", "pending", "pending", "pending", "passed"],
  );
  assert.equal(out.items[6].manual_event_index, 2);
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () => call(base({ space_id: "other-space" })),
    (e: any) => e instanceof VerificationChecklistCoreError &&
      e.reason === "space_mismatch",
  );
  assert.throws(
    () => dispatchVerificationChecklist({
      space_id: "global_legacy", method: "nope", params: {},
    }),
    (e: any) => e.reason === "unknown_method",
  );
});
