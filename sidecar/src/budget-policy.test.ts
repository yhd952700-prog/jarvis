// Budget policy core tests: upstream Paperclip validator bounds
// (MIT @76e93e69) + JARVIS soft adaptations + Space negative tests.
import assert from "node:assert/strict";
import { describe, it } from "node:test";

import {
  BudgetPolicyError,
  dispatchBudgetPolicy,
  evaluateBudget,
  usdToMicro,
  validateIncidentResolution,
  validatePolicy,
  windowBounds,
} from "./budget-policy.ts";

const NOW = Date.UTC(2026, 11, 19, 12, 0, 0);

function policy(partial: Record<string, unknown> = {}) {
  return {
    scope_type: "agent",
    scope_id: "agent-0001",
    space_id: "sp1",
    amount: "10000",
    warn_percent: 80,
    ...partial,
  };
}

describe("validatePolicy (upstream validator bounds)", () => {
  it("defaults metric/window and normalizes ids", () => {
    const normalized = validatePolicy(policy({ scope_id: " agent-0001 " }));
    assert.equal(normalized.metric, "billed_cents");
    assert.equal(normalized.window_kind, "calendar_month_utc");
    assert.equal(normalized.scope_id, "agent-0001");
    assert.equal(normalized.unpriced_usage_policy, "allow");
  });

  it("refuses out-of-bounds amount/warn/reservation", () => {
    for (const bad of [
      policy({ amount: "-1" }),
      policy({ amount: "2147483648" }),
      policy({ amount: 10.5 }),
      policy({ warn_percent: 0 }),
      policy({ warn_percent: 100 }),
      policy({ reservation_cents: "-5" }),
    ]) {
      assert.throws(() => validatePolicy(bad), BudgetPolicyError);
    }
  });

  it("jarvis metrics keep 10^18 bound, exact beyond safe integer", () => {
    const big = validatePolicy(
      policy({ metric: "tokens", amount: "999999999999999999" }),
    );
    assert.equal(big.amount, "999999999999999999");
    assert.throws(
      () => validatePolicy(policy({ metric: "tokens", amount: "1000000000000000001" })),
      BudgetPolicyError,
    );
  });

  it("scope rules: id required, global refused, space mirror", () => {
    assert.throws(
      () => validatePolicy({ scope_type: "agent", amount: "100" }),
      BudgetPolicyError,
    );
    assert.throws(
      () => validatePolicy(policy({ scope_type: "department", scope_id: "global" })),
      BudgetPolicyError,
    );
    assert.throws(
      () => validatePolicy(policy({ scope_type: "space", scope_id: "sp1", space_id: "sp2" })),
      BudgetPolicyError,
    );
    const space = validatePolicy(
      policy({ scope_type: "space", scope_id: "sp1", space_id: "" }),
    );
    assert.equal(space.space_id, "sp1");
  });
});

describe("evaluateBudget (soft judgement)", () => {
  it("ok / warning at warn percent / over soft limit", () => {
    assert.equal(evaluateBudget(policy(), "100", "0", NOW).status, "ok");
    const warn = evaluateBudget(policy(), "8000", "0", NOW);
    assert.equal(warn.status, "warning");
    assert.equal(warn.threshold_type, "soft");
    assert.equal(warn.recommended_action, "notify");
    assert.equal(warn.utilization_percent, 80);
    const over = evaluateBudget(policy(), "12500", "0", NOW);
    assert.equal(over.status, "warning"); // soft: never hard_stop by default
    assert.equal(over.recommended_action, "request_approval_soft_limit");
    assert.equal(over.remaining_amount, "-2500");
    assert.equal(over.incident?.threshold_type, "soft");
  });

  it("hard stop only when explicitly enabled", () => {
    const hard = evaluateBudget(
      policy({ hard_stop_enabled: true }),
      "10000",
      "0",
      NOW,
    );
    assert.equal(hard.status, "hard_stop");
    assert.equal(hard.threshold_type, "hard");
    assert.equal(
      hard.recommended_action,
      "request_approval_to_pause_or_raise_budget",
    );
  });

  it("unpriced usage surfaces, never silent ok; block verdict kept", () => {
    const soft = evaluateBudget(policy(), "100", "3", NOW);
    assert.equal(soft.status, "warning");
    assert.equal(soft.unpriced_usage_blocked, false);
    assert.equal(soft.recommended_action, "request_approval_unpriced_usage");
    const blocked = evaluateBudget(
      policy({ unpriced_usage_policy: "block" }),
      "100",
      "3",
      NOW,
    );
    assert.equal(blocked.unpriced_usage_blocked, true);
  });

  it("inactive policy: ok, no incident, none_inactive", () => {
    const idle = evaluateBudget(
      policy({ is_active: false, unpriced_usage_policy: "block" }),
      "999999",
      "5",
      NOW,
    );
    assert.equal(idle.status, "ok");
    assert.equal(idle.incident, null);
    assert.equal(idle.unpriced_usage_blocked, false);
    assert.equal(idle.recommended_action, "none_inactive");
  });

  it("zero amount: idle ok, any spend over limit", () => {
    assert.equal(evaluateBudget(policy({ amount: "0" }), "0", "0", NOW).status, "ok");
    const spent = evaluateBudget(policy({ amount: "0" }), "1", "0", NOW);
    assert.equal(spent.status, "warning");
    assert.equal(spent.utilization_percent, null);
  });

  it("negative observed/unpriced refused; utilization half-even", () => {
    assert.throws(() => evaluateBudget(policy(), "-1", "0", NOW), BudgetPolicyError);
    assert.throws(() => evaluateBudget(policy(), "0", "-1", NOW), BudgetPolicyError);
    // 1/1600000 = 0.0000625% -> 0.0001 half-up, 0 half-even at 4dp? exact:
    // percent=0.0000625, scaled=0.625 -> rounds to 1 => 0.0001
    const ev = evaluateBudget(
      policy({ metric: "tokens", amount: "1600000" }),
      "1",
      "0",
      NOW,
    );
    assert.equal(ev.utilization_percent, 0.0001);
    // 1/800000 = 0.000125% scaled 1.25 -> 1 => 0.0001
    const ev2 = evaluateBudget(
      policy({ metric: "tokens", amount: "800000" }),
      "1",
      "0",
      NOW,
    );
    assert.equal(ev2.utilization_percent, 0.0001);
  });
});

describe("windowBounds / incident resolution / usd", () => {
  it("calendar month, rolling, lifetime", () => {
    const month = windowBounds("calendar_month_utc", NOW);
    assert.equal(month.window_start_ms, Date.UTC(2026, 11, 1));
    assert.equal(month.window_end_ms, Date.UTC(2027, 0, 1));
    const rolling = windowBounds("rolling_24h", NOW);
    assert.equal(
      (rolling.window_end_ms as number) - (rolling.window_start_ms as number),
      24 * 3_600_000,
    );
    assert.deepEqual(windowBounds("lifetime", NOW), {
      window_start_ms: null,
      window_end_ms: null,
    });
    assert.throws(() => windowBounds("weekly", NOW), BudgetPolicyError);
  });

  it("raise_budget_and_resume requires in-bounds amount", () => {
    assert.equal(validateIncidentResolution("keep_paused", null), "keep_paused");
    assert.throws(
      () => validateIncidentResolution("raise_budget_and_resume", null),
      BudgetPolicyError,
    );
    assert.equal(
      validateIncidentResolution("raise_budget_and_resume", "20000"),
      "raise_budget_and_resume",
    );
    assert.throws(
      () => validateIncidentResolution("raise_budget_and_resume", "-1"),
      BudgetPolicyError,
    );
  });

  it("usdToMicro HALF_UP away from zero, exponent forms", () => {
    assert.equal(usdToMicro("1.005"), 1_005_000n);
    assert.equal(usdToMicro("0.0000005"), 1n);
    assert.equal(usdToMicro("-0.0000005"), -1n);
    assert.equal(usdToMicro("1e-7"), 0n);
    assert.equal(usdToMicro("2.5e3"), 2_500_000_000n);
    assert.throws(() => usdToMicro("abc"), BudgetPolicyError);
  });
});

describe("dispatch Space guard (fail closed)", () => {
  it("matching envelope evaluates; cross-space refused", () => {
    const ok = dispatchBudgetPolicy({
      space_id: "sp1",
      method: "evaluate",
      params: { policy: policy(), observed_amount: "9000", now_ms: NOW },
    });
    assert.equal(
      (ok.evaluation as Record<string, unknown>).status,
      "warning",
    );
    assert.throws(
      () =>
        dispatchBudgetPolicy({
          space_id: "sp2",
          method: "evaluate",
          params: { policy: policy(), observed_amount: "1", now_ms: NOW },
        }),
      (error: unknown) =>
        error instanceof BudgetPolicyError && error.reason === "cross_space",
    );
  });

  it("unbound policy only under global_legacy; missing space refused", () => {
    const unbound = policy({ space_id: "" });
    const ok = dispatchBudgetPolicy({
      space_id: "global_legacy",
      method: "evaluate",
      params: { policy: unbound, observed_amount: "1", now_ms: NOW },
    });
    assert.equal((ok.evaluation as Record<string, unknown>).space_id, "");
    assert.throws(
      () =>
        dispatchBudgetPolicy({
          space_id: "sp1",
          method: "evaluate",
          params: { policy: unbound, observed_amount: "1", now_ms: NOW },
        }),
      BudgetPolicyError,
    );
    assert.throws(
      () =>
        dispatchBudgetPolicy({
          space_id: "",
          method: "evaluate",
          params: { policy: policy(), observed_amount: "1" },
        }),
      (error: unknown) =>
        error instanceof BudgetPolicyError && error.reason === "space_missing",
    );
  });

  it("unknown method refused; evaluate_usd clamps and judges micro", () => {
    assert.throws(
      () => dispatchBudgetPolicy({ space_id: "sp1", method: "nope", params: {} }),
      BudgetPolicyError,
    );
    const out = dispatchBudgetPolicy({
      space_id: "sp1",
      method: "evaluate_usd",
      params: {
        limit_usd: "10.00",
        observed_usd: "11.00",
        scope_type: "agent",
        scope_id: "bot-1",
        space_id: "sp1",
        now_ms: NOW,
      },
    });
    const ev = out.evaluation as Record<string, unknown>;
    assert.equal(ev.amount, "10000000");
    assert.equal(ev.observed_amount, "11000000");
    assert.equal(ev.status, "warning");
    assert.equal(ev.metric, "billed_micro_usd");
  });
});
