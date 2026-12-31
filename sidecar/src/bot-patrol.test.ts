import assert from "node:assert/strict";
import test from "node:test";

import {
  assessPump,
  BotPatrolError,
  dispatchBotPatrol,
  progressSnapshot,
  restartGuard,
} from "./bot-patrol.ts";

function status(over: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    bot_id: "bot-1",
    state: "running",
    stop_reason: null,
    resident: true,
    started_at: 100.0,
    tracked_goals: { g1: "running" },
    monthly_tokens_used: 10,
    current_item_id: "i1",
    deferred: 0,
    ...over,
  };
}

const QUEUE = { queued: 0, running: 1 };

function assess(
  pump: Record<string, unknown>,
  over: Record<string, unknown> = {},
) {
  return assessPump({
    pump_status: pump,
    queue_status: QUEUE,
    estop_active: false,
    bot_state: {},
    now: 1000.0,
    stall_seconds: 900.0,
    ...over,
  });
}

test("protected and terminal verdicts never restart", () => {
  assert.equal(assess(status({ state: "suspended" })).reason,
    "suspended_paused");
  const estop = assess(status({ state: "idle", resident: false }),
    { estop_active: true });
  assert.equal(estop.verdict, "protected");
  assert.equal(estop.reason, "emergency_stop");
  assert.equal(estop.snapshot, null);
  for (const reason of ["goal_complete", "budget_exceeded"]) {
    const v = assess(status({ state: "stopped", stop_reason: reason,
      resident: false }));
    assert.equal(v.verdict, "terminal");
    assert.equal(v.reason, reason);
  }
});

test("stalled reasons: loop_dead, never_started, stopped, no_progress", () => {
  assert.equal(assess(status({ state: "idle", resident: false })).reason,
    "loop_dead");
  assert.equal(assess(status({ state: "idle", resident: false,
    started_at: null })).reason, "never_started");
  assert.equal(assess(status({ state: "stopped", resident: false })).reason,
    "stopped_with_pending_work");
  const first = assess(status());
  assert.equal(first.verdict, "ok");
  const botState = { snapshot: first.snapshot,
    snapshot_since: first.snapshot_since };
  assert.equal(assess(status(), { bot_state: botState, now: 1500.0 }).verdict,
    "ok");
  const stalled = assess(status(), { bot_state: botState, now: 1901.0 });
  assert.equal(stalled.verdict, "stalled");
  assert.equal(stalled.reason, "no_progress");
  // Progress (snapshot change) restarts the clock.
  const progressed = assess(status({ monthly_tokens_used: 99 }),
    { bot_state: botState, now: 1902.0 });
  assert.equal(progressed.verdict, "ok");
  assert.equal(progressed.snapshot_since, 1902.0);
});

test("no pending work is ok even when dead; snapshot fingerprint is stable", () => {
  const v = assess(status({ state: "idle", resident: false,
    tracked_goals: { g1: "completed" } }),
  { queue_status: { queued: 0, running: 0 } });
  assert.equal(v.verdict, "ok");
  assert.equal(v.reason, "no_pending_work");
  // Python json.dumps(sort_keys=True)+sha256[:16] byte form, pinned so
  // persisted patrol_state.json snapshots stay comparable.
  assert.equal(progressSnapshot(status(), QUEUE), "256fa921542558b3");
  assert.equal(progressSnapshot(status(), QUEUE),
    progressSnapshot(status(), { running: 1, queued: 0 }));
  assert.notEqual(progressSnapshot(status(), QUEUE),
    progressSnapshot(status({ monthly_tokens_used: 11 }), QUEUE));
});

test("restart guard: cap, probation cap, backoff, escalation window", () => {
  const guard = (over: Record<string, unknown>) => restartGuard({
    probation: "promoted",
    restarts: [],
    escalated_window: null,
    now: 10000.0,
    window_seconds: 3600.0,
    max_restarts: 3,
    probation_max_restarts: 1,
    base_backoff_seconds: 60.0,
    ...over,
  });
  assert.equal(guard({}).action, "restart");
  const capped = guard({ restarts: [9000.0, 9500.0, 9900.0] });
  assert.equal(capped.action, "escalated");
  assert.equal(capped.escalate_notify, true);
  assert.equal(capped.window_bucket, 2);
  assert.equal(guard({ restarts: [9000.0, 9500.0, 9900.0],
    escalated_window: 2 }).escalate_notify, false);
  assert.equal(guard({ probation: "probation", restarts: [9900.0] }).action,
    "escalated");
  assert.equal(guard({ probation: "supervised", restarts: [9900.0] }).action,
    "escalated");
  const backoff = guard({ restarts: [9940.0] });
  assert.equal(backoff.action, "backoff_wait");
  assert.equal(backoff.backoff_seconds, 120.0);
  // Restarts outside the window do not count.
  assert.equal(guard({ restarts: [1000.0, 2000.0, 3000.0] }).action,
    "restart");
});

test("dispatch enforces the Space envelope guard", () => {
  const params = {
    pump_status: status(),
    queue_status: QUEUE,
    estop_active: false,
    bot_state: {},
    now: 1000.0,
    stall_seconds: 900.0,
  };
  const ok = dispatchBotPatrol({ space_id: "space-a", method: "assess_pump",
    params });
  assert.equal(ok.verdict, "ok");
  assert.throws(
    () => dispatchBotPatrol({ space_id: "space-a", method: "assess_pump",
      params: { ...params, bot_space_id: "space-b" } }),
    (err: unknown) => err instanceof BotPatrolError &&
      err.reason === "space_mismatch",
  );
  assert.throws(
    () => dispatchBotPatrol({ space_id: "", method: "assess_pump", params }),
    (err: unknown) => err instanceof BotPatrolError &&
      err.reason === "space_missing",
  );
  assert.throws(
    () => dispatchBotPatrol({ space_id: "global_legacy", method: "nope",
      params }),
    (err: unknown) => err instanceof BotPatrolError &&
      err.reason === "unknown_method",
  );
});
