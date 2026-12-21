import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchOpsActivity,
  OpsActivityCoreError,
} from "./ops-activity.ts";

const who = (truthy: boolean, code: number | null) => ({ truthy, code });
const observeEvent = (over: Record<string, unknown> = {}) => ({
  bad: null,
  principal: who(true, 1),
  actor: who(false, null),
  event_type: { is_str: true, value: "task_done" },
  ...over,
});
const observe = (params: Record<string, unknown>) =>
  dispatchOpsActivity({
    space_id: "global_legacy",
    method: "observe",
    params: { bot_code: 1, empty_code: 0, events: [], ...params },
  }) as any;
const stamp = (kind: string, value: number | null, error: string | null = null) => ({
  truthy: true,
  kind,
  value,
  error,
});
const replayEvent = (over: Record<string, unknown> = {}) => ({
  bad: null,
  correlation_code: 1,
  timestamp: stamp("finite", 0),
  ...over,
});
const replay = (params: Record<string, unknown>) =>
  dispatchOpsActivity({
    space_id: "global_legacy",
    method: "replay",
    params: { task_code: 1, include_all: false, events: [], ...params },
  }) as any;

test("observe: principal fallback, empty principal, state_change, cap 20", () => {
  const events = [
    observeEvent(), // principal == bot: kept
    observeEvent({ principal: who(false, null), actor: who(true, 1) }), // actor fallback
    observeEvent({ principal: who(false, null), actor: who(false, null) }), // empty kept
    observeEvent({ principal: who(true, 2), actor: who(true, 1) }), // other principal wins
    observeEvent({ event_type: { is_str: true, value: "state_change" } }),
    observeEvent({ event_type: { is_str: false, value: null } }), // non-str kept
  ];
  assert.deepEqual(observe({ events }).kept, [0, 1, 2, 5]);
  const many = Array.from({ length: 25 }, () => observeEvent());
  assert.equal(observe({ events: many }).kept.length, 20);
  assert.equal(observe({ events: many }).count, 20);
});

test("observe: a bad row anywhere errors, even past the cap", () => {
  const events = [
    ...Array.from({ length: 25 }, () => observeEvent()),
    observeEvent({ bad: "str" }),
  ];
  assert.equal(observe({ events }).error, "AttributeError");
});

test("replay: stable timestamp sort, filter, step keeps sorted position", () => {
  const out = replay({
    events: [
      replayEvent({ timestamp: stamp("finite", 30) }),
      replayEvent({ correlation_code: 2, timestamp: stamp("finite", 10) }),
      replayEvent({ timestamp: stamp("finite", 10) }),
      replayEvent({ timestamp: stamp("nan", null) }),
      replayEvent({ timestamp: stamp("finite", -5) }),
    ],
  });
  // sorted order by key (NaN compares equal to everything, stable):
  // -5 (idx4), 10 (idx1), 10 (idx2), 30 (idx0), NaN (idx3) or as
  // timsort leaves it; filtered steps keep their sorted positions.
  assert.equal(out.count, 4);
  assert.deepEqual(
    out.steps.map((s: any) => s.index).sort(),
    [0, 2, 3, 4],
  );
  const byIndex = new Map(out.steps.map((s: any) => [s.index, s.step]));
  assert.equal(byIndex.get(4), 1);
  assert.equal(byIndex.get(2), 3);
  const all = replay({
    include_all: true,
    events: [
      replayEvent({ correlation_code: 9, timestamp: stamp("finite", 2) }),
      replayEvent({ correlation_code: 8, timestamp: stamp("finite", 1) }),
    ],
  });
  assert.deepEqual(all.steps, [
    { index: 1, step: 1 },
    { index: 0, step: 2 },
  ]);
});

test("replay: first bad row / conversion error in event order wins", () => {
  assert.equal(
    replay({
      events: [
        replayEvent({ timestamp: stamp("finite", null, "ValueError") }),
        replayEvent({ bad: "int" }),
      ],
    }).error,
    "ValueError",
  );
  assert.equal(
    replay({
      events: [
        replayEvent({ bad: "int" }),
        replayEvent({ timestamp: stamp("finite", null, "ValueError") }),
      ],
    }).error,
    "AttributeError",
  );
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () =>
      dispatchOpsActivity({
        space_id: "global_legacy",
        method: "observe",
        params: { space_id: "other-space", events: [] },
      }),
    OpsActivityCoreError,
  );
  assert.throws(
    () =>
      dispatchOpsActivity({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    OpsActivityCoreError,
  );
  assert.throws(
    () =>
      dispatchOpsActivity({ space_id: "", method: "observe", params: {} }),
    OpsActivityCoreError,
  );
});
