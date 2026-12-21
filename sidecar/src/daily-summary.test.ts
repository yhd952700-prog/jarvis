import assert from "node:assert/strict";
import test from "node:test";

import { dispatchDailySummary, DailySummaryCoreError } from "./daily-summary.ts";

const fact = (value: unknown) => {
  if (value === null || value === undefined)
    return { kind: "null", value: null, truthy: false };
  if (typeof value === "boolean")
    return { kind: "bool", value, truthy: value };
  if (typeof value === "number")
    return Number.isInteger(value)
      ? { kind: "int", value: String(value), truthy: value !== 0 }
      : { kind: "float", value, truthy: value !== 0 };
  if (typeof value === "string")
    return { kind: "string", value, truthy: value.length > 0 };
  return { kind: "other", value: null, truthy: true };
};

const build = (params: Record<string, unknown>) =>
  dispatchDailySummary({
    space_id: "global_legacy",
    method: "build",
    params,
  }) as any;

test("daily summary aggregation with quirks", () => {
  const out = build({
    rows: [
      { is_target: true, total: fact(300), tokens_in: fact(1), tokens_out: fact(2), actor_code: 1, actor_rank: 1, actor_truthy: true },
      { is_target: true, total: fact(0), tokens_in: fact(100), tokens_out: fact(50), actor_code: 0, actor_rank: 0, actor_truthy: true },
      { is_target: true, total: fact(null), tokens_in: fact(0), tokens_out: fact(0), actor_code: 1, actor_rank: 1, actor_truthy: true },
      { is_target: false, total: fact(999), tokens_in: fact(0), tokens_out: fact(0), actor_code: 2, actor_rank: 2, actor_truthy: true },
      { is_target: true, total: fact(" 1_0 "), tokens_in: fact(0), tokens_out: fact(0), actor_code: 3, actor_rank: 3, actor_truthy: false },
    ],
    events: [
      { is_target: true, outcome: "success", event_type: "access_allowed" },
      { is_target: true, outcome: "success", event_type: "access_allowed" },
      { is_target: true, outcome: "deny", event_type: "access_denied" },
      { is_target: true, outcome: "blocked", event_type: "state_change" },
      { is_target: true, outcome: "failure", event_type: "" },
      { is_target: true, outcome: "success", event_type: "" },
      { is_target: false, outcome: "deny", event_type: "goal_control" },
      { is_target: true, outcome: "ok", event_type: "mystery_code" },
    ],
    blocked_initial: ["goal_control", "access_denied"],
  });
  assert.deepEqual(out, {
    outputs: 4,
    tokens_used: "460",
    worked_bot_codes: [0, 1],
    jobs_done: ["access_allowed", "mystery_code"],
    blocked_or_tripped: ["", "access_denied", "goal_control"],
    done_human: ["放行访问", "其他操作"],
    blocked_human: ["其他操作", "拒绝访问", "目标管理"],
    error: null,
  });
});

test("daily summary conversion error reported in row order", () => {
  const out = build({
    rows: [
      { is_target: true, total: fact(0), tokens_in: fact("nope"), tokens_out: fact([]), actor_code: 0, actor_rank: 0, actor_truthy: false },
    ],
    events: [],
    blocked_initial: [],
  });
  assert.equal(out.error, "ValueError");
  const out2 = build({
    rows: [
      { is_target: true, total: fact([]), tokens_in: fact("nope"), tokens_out: fact(0), actor_code: 0, actor_rank: 0, actor_truthy: false },
    ],
    events: [],
    blocked_initial: [],
  });
  assert.equal(out2.error, "TypeError");
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () =>
      dispatchDailySummary({
        space_id: "global_legacy",
        method: "build",
        params: { space_id: "other" },
      }),
    DailySummaryCoreError,
  );
  assert.throws(
    () =>
      dispatchDailySummary({ space_id: "", method: "build", params: {} }),
    DailySummaryCoreError,
  );
  assert.throws(
    () =>
      dispatchDailySummary({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    DailySummaryCoreError,
  );
});
