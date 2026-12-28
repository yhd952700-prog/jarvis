import assert from "node:assert/strict";
import test from "node:test";

import {
  ResourceStewardCoreError,
  dispatchResourceSteward,
} from "./resource-steward.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchResourceSteward({
    space_id: "global_legacy",
    method,
    params,
  });
}

const CALM = {
  cpu_pct: 10,
  mem_pct: 20,
  last_activity_age_sec: null,
  activity_file_age_sec: null,
  level: "normal",
  pending_level: null,
  pending_count: 0,
};

test("calm machine stays normal with no pending change", () => {
  assert.deepEqual(call("evaluate_pressure", CALM), {
    sampling_unavailable: false,
    owner_active: false,
    raw_level: "normal",
    level: "normal",
    pending_level: null,
    pending_count: 0,
  });
});

test("thresholds are exact: busy 70/80, strained 90/92", () => {
  const raw = (cpu: number, mem: number) =>
    call("evaluate_pressure", { ...CALM, cpu_pct: cpu, mem_pct: mem })
      .raw_level;
  assert.equal(raw(69.9, 79.9), "normal");
  assert.equal(raw(70, 20), "busy");
  assert.equal(raw(10, 80), "busy");
  assert.equal(raw(89.9, 91.9), "busy");
  assert.equal(raw(90, 20), "strained");
  assert.equal(raw(10, 92), "strained");
});

test("owner window is [0, 120] on either signal and raises one notch", () => {
  const raised = call("evaluate_pressure", {
    ...CALM,
    cpu_pct: 50,
    last_activity_age_sec: 120,
  });
  assert.equal(raised.owner_active, true);
  assert.equal(raised.raw_level, "busy");
  const stale = call("evaluate_pressure", {
    ...CALM,
    cpu_pct: 50,
    last_activity_age_sec: 120.1,
    activity_file_age_sec: -5,
  });
  assert.equal(stale.owner_active, false);
  assert.equal(stale.raw_level, "normal");
  // Owner raise never pushes past strained, and busy+owner floors
  // raise to strained.
  assert.equal(
    call("evaluate_pressure", {
      ...CALM,
      cpu_pct: 75,
      activity_file_age_sec: 0,
    }).raw_level,
    "strained",
  );
  assert.equal(
    call("evaluate_pressure", {
      ...CALM,
      cpu_pct: 95,
      last_activity_age_sec: 1,
    }).raw_level,
    "strained",
  );
});

test("hysteresis needs two consecutive samples and clears on match", () => {
  const hot = { ...CALM, cpu_pct: 95 };
  const first = call("evaluate_pressure", hot);
  assert.equal(first.level, "normal");
  assert.equal(first.pending_level, "strained");
  assert.equal(first.pending_count, 1);
  const second = call("evaluate_pressure", {
    ...hot,
    pending_level: first.pending_level,
    pending_count: first.pending_count,
  });
  assert.equal(second.level, "strained");
  assert.equal(second.pending_level, null);
  assert.equal(second.pending_count, 0);
  const cleared = call("evaluate_pressure", {
    ...CALM,
    pending_level: "busy",
    pending_count: 1,
  });
  assert.equal(cleared.level, "normal");
  assert.equal(cleared.pending_level, null);
});

test("sampling unavailable is conservatively normal, state echoed", () => {
  assert.deepEqual(
    call("evaluate_pressure", {
      ...CALM,
      cpu_pct: null,
      mem_pct: null,
      level: "busy",
      pending_level: "strained",
      pending_count: 1,
      last_activity_age_sec: 10,
    }),
    {
      sampling_unavailable: true,
      owner_active: true,
      raw_level: null,
      level: "normal",
      pending_level: "strained",
      pending_count: 1,
    },
  );
});

test("throttle mapping: light runs, strained defers, owner tightens", () => {
  const decide = (params: Record<string, unknown>) =>
    call("throttle_decision", params).decision;
  assert.equal(
    decide({ weight_kind: "string", weight_text: " Light ", level: null }),
    "run",
  );
  assert.equal(
    decide({ weight_kind: "number", weight_number: 1, level: null }),
    "run",
  );
  assert.equal(
    decide({ weight_kind: "string", weight_text: "heavy", level: null }),
    null,
  );
  assert.equal(
    decide({
      weight_kind: "string",
      weight_text: "HIGH",
      level: "normal",
      owner_active: true,
    }),
    "slow",
  );
  assert.equal(
    decide({
      weight_kind: "number",
      weight_number: 3,
      level: "busy",
      owner_active: true,
    }),
    "defer",
  );
  assert.equal(
    decide({
      weight_kind: "other",
      level: "strained",
      owner_active: false,
    }),
    "defer",
  );
  assert.equal(
    decide({
      weight_kind: "string",
      weight_text: "medium",
      level: "busy",
      owner_active: false,
    }),
    "slow",
  );
});

test("out-of-domain facts fail closed, never a calm verdict", () => {
  for (const params of [
    { ...CALM, cpu_pct: -1 },
    { ...CALM, cpu_pct: null },
    { ...CALM, level: "panic" },
    { ...CALM, pending_level: "busy", pending_count: 0 },
    { ...CALM, pending_count: 1 },
    { ...CALM, last_activity_age_sec: "recent" },
  ]) {
    assert.throws(
      () => call("evaluate_pressure", params),
      ResourceStewardCoreError,
    );
  }
  assert.throws(
    () => call("throttle_decision", { weight_kind: "vibes", level: null }),
    ResourceStewardCoreError,
  );
});

test("space claim mismatch and unknown method are refused", () => {
  assert.throws(
    () =>
      dispatchResourceSteward({
        space_id: "global_legacy",
        method: "evaluate_pressure",
        params: { ...CALM, resource_steward_space_id: "other-space" },
      }),
    ResourceStewardCoreError,
  );
  assert.throws(() => call("explode", {}), ResourceStewardCoreError);
});

test("shadow heavy spellings fold to heavy (resource-check-b)", () => {
  const decide = (text: string) =>
    call("throttle_decision", {
      weight_kind: "string",
      weight_text: text,
      level: "busy",
      owner_active: true,
    }).decision;
  // busy+owner: heavy defers, normal only slows.
  for (const text of [
    "hea\u200bvy", "hea\ufe0fvy", "h\u0435avy", "hea-vy",
    "heavy.", "heavy!", "h e a v y", "\u1e25eavy", "heavy\u20d0",
  ]) {
    assert.equal(decide(text), "defer", text);
  }
  assert.equal(decide("medium"), "slow");
  assert.equal(decide("notheavy"), "slow");
});
