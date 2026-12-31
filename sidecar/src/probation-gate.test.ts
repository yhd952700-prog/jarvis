import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchProbationGate,
  ProbationGateError,
} from "./probation-gate.ts";

function call(
  method: string,
  params: Record<string, unknown> = {},
): Record<string, unknown> {
  return dispatchProbationGate({
    space_id: "global_legacy",
    method,
    params,
  });
}

test("new record enters probation, legacy reads promoted", () => {
  const fresh = call("new_record", { origin: "created", now: 123 }).record as
    Record<string, unknown>;
  assert.equal(fresh.state, "probation");
  assert.equal(fresh.approved_streak, 0);
  assert.deepEqual(fresh.pending, {});
  const legacy = call("legacy_record").record as Record<string, unknown>;
  assert.equal(legacy.state, "promoted");
  assert.equal(legacy.origin, "legacy");
});

test("normalize: missing/corrupt is legacy, counters keep Python int()", () => {
  assert.equal(call("normalize", { present: false }).state, "promoted");
  assert.equal(
    call("normalize", { present: true, state: "bogus" }).legacy,
    true,
  );
  const record = call("normalize", {
    present: true,
    state: "supervised",
    origin: "",
    approved_streak: " 12 ",
    total_approved: 2.9,
    total_rejected: true,
    pending_is_dict: true,
    history_is_list: false,
  });
  assert.equal(record.origin, "created");
  assert.equal(record.approved_streak, 12);
  assert.equal(record.total_approved, 2);
  assert.equal(record.total_rejected, 1);
  assert.equal(record.pending_keep, true);
  assert.equal(record.history_keep, false);
  assert.throws(
    () =>
      call("normalize", {
        present: true,
        state: "probation",
        approved_streak: "x",
      }),
    (error: unknown) =>
      error instanceof ProbationGateError &&
      error.reason === "counter_value" &&
      error.message === "invalid literal for int() with base 10: 'x'",
  );
});

test("classify: high-risk kinds and levels, token normalisation", () => {
  for (const kind of ["send", " Publish ", "DELETE_FILE", "credential"]) {
    assert.equal(
      call("classify", { action_is_dict: true, kind, risk: "low" }).risk,
      "high",
    );
  }
  assert.equal(
    call("classify", { action_is_dict: true, kind: "tool_call", risk: "CRITICAL" })
      .risk,
    "high",
  );
  assert.equal(
    call("classify", { action_is_dict: true, kind: "tool_call", risk: "medium" })
      .risk,
    "normal",
  );
  assert.equal(call("classify", { action_is_dict: false }).risk, "normal");
});

test("authorize: probation denies high, reviews rest; supervised reviews high only", () => {
  const deny = call("authorize", {
    state: "probation",
    action_is_dict: true,
    kind: "send",
    history_length: 100,
  });
  assert.equal(deny.decision, "deny");
  assert.equal(deny.reason, "high_risk_unavailable_on_probation");
  assert.equal(deny.history_drop, 1);
  const review = call("authorize", {
    state: "probation",
    action_is_dict: true,
    kind: "tool_call",
    history_length: 0,
  });
  assert.equal(review.decision, "needs_approval");
  assert.equal(review.reason, "probation_requires_approval");
  assert.equal(review.risk_level, "MEDIUM");
  const supervised = call("authorize", {
    state: "supervised",
    action_is_dict: true,
    kind: "tool_call",
    history_length: 0,
  });
  assert.equal(supervised.decision, "allow");
  const supervisedHigh = call("authorize", {
    state: "supervised",
    action_is_dict: true,
    kind: "payment",
    history_length: 0,
  });
  assert.equal(supervisedHigh.decision, "needs_approval");
  assert.equal(supervisedHigh.reason, "high_risk_requires_approval");
  assert.equal(supervisedHigh.risk_level, "HIGH");
  assert.equal(
    call("authorize", { state: "promoted", action_is_dict: true, kind: "send" })
      .decision,
    "allow",
  );
  // Unknown state reads as promoted level, as the deleted Python did.
  assert.equal(
    call("authorize", { state: "bogus", action_is_dict: true, kind: "send" })
      .decision,
    "allow",
  );
});

test("decide: streak promotes one level, rejection zeroes streak", () => {
  const promoted = call("decide", {
    state: "probation",
    approved_streak: 4,
    total_approved: 4,
    total_rejected: 0,
    approved: true,
    history_length: 100,
  });
  assert.equal(promoted.promoted_to, "supervised");
  assert.equal(promoted.approved_streak, 0);
  assert.equal(promoted.total_approved, 5);
  assert.deepEqual(promoted.history_drops, [1, 1]);
  const rejected = call("decide", {
    state: "supervised",
    approved_streak: 4,
    total_approved: 9,
    total_rejected: 1,
    approved: false,
    history_length: 0,
  });
  assert.equal(rejected.promoted_to, null);
  assert.equal(rejected.approved_streak, 0);
  assert.equal(rejected.total_rejected, 2);
});

test("set_state: demotion resets streak, unknown state refused", () => {
  const demoted = call("set_state", {
    state: "promoted",
    approved_streak: 3,
    target: "probation",
    history_length: 0,
  });
  assert.equal(demoted.streak_reset, true);
  assert.equal(demoted.approved_streak, 0);
  assert.equal(demoted.audit_outcome, "deny");
  const raised = call("set_state", {
    state: "probation",
    approved_streak: 3,
    target: "promoted",
    history_length: 0,
  });
  assert.equal(raised.streak_reset, false);
  assert.equal(raised.audit_outcome, "allow");
  assert.throws(
    () => call("set_state", { state: "probation", target: "bogus" }),
    (error: unknown) =>
      error instanceof ProbationGateError && error.reason === "unknown_state",
  );
});

test("state_view counts only pending entries on a kept pending map", () => {
  const view = call("state_view", {
    present: true,
    state: "probation",
    origin: "created",
    approved_streak: 2,
    total_approved: 2,
    total_rejected: 0,
    pending_is_dict: true,
    history_is_list: true,
    pending_statuses: ["pending", "approved", "pending", null],
  });
  assert.equal(view.level, 0);
  assert.equal(view.required_streak, 5);
  assert.equal(view.pending_approvals, 2);
});

test("dispatch: probation submits, approved slip consumes once", () => {
  const base = {
    present: true,
    state: "probation",
    origin: "created",
    approved_streak: 0,
    total_approved: 0,
    total_rejected: 0,
    pending_is_dict: true,
    history_is_list: true,
    history_length: 0,
  };
  const submit = call("dispatch", { ...base, has_approval_id: false });
  assert.equal(submit.allowed, false);
  assert.equal(submit.action, "submit");
  assert.equal(submit.reason, "probation_requires_approval");
  const consume = call("dispatch", {
    ...base,
    has_approval_id: true,
    entry_is_dict: true,
    entry_status: "approved",
    entry_consumed: false,
    workflow_status: "approved",
  });
  assert.equal(consume.allowed, true);
  assert.equal(consume.action, "consume");
  const invalid = call("dispatch", {
    ...base,
    has_approval_id: true,
    entry_is_dict: true,
    entry_status: "approved",
    entry_consumed: true,
    workflow_status: "approved",
  });
  assert.equal(invalid.allowed, false);
  assert.equal(invalid.reason, "approval_not_valid");
  assert.equal(
    call("dispatch", { present: false, has_approval_id: false }).allowed,
    true,
  );
});

test("execute: only an approved unconsumed slip executes", () => {
  assert.deepEqual(call("execute", { entry_is_dict: false }), {
    allowed: false,
    reason: "unknown_approval",
  });
  assert.equal(
    call("execute", { entry_is_dict: true, entry_status: "pending" }).reason,
    "approval_pending",
  );
  assert.equal(
    call("execute", {
      entry_is_dict: true,
      entry_status: "approved",
      entry_consumed: true,
      workflow_status: "approved",
    }).reason,
    "approval_already_consumed",
  );
  assert.equal(
    call("execute", {
      entry_is_dict: true,
      entry_status: "approved",
      entry_consumed: false,
      workflow_status: "approved",
    }).allowed,
    true,
  );
});

test("space guard refuses cross-space payload claims", () => {
  assert.throws(
    () =>
      dispatchProbationGate({
        space_id: "global_legacy",
        method: "required_streak",
        params: { probation_space_id: "space-b" },
      }),
    (error: unknown) =>
      error instanceof ProbationGateError && error.reason === "space_mismatch",
  );
  assert.throws(
    () => dispatchProbationGate({ method: "required_streak", params: {} }),
    (error: unknown) =>
      error instanceof ProbationGateError && error.reason === "space_missing",
  );
});
