import assert from "node:assert/strict";
import test from "node:test";

import { dispatchRoutineConfig } from "./routine-config-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchRoutineConfig({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, any>;
}

const num = (value: number) => ({ kind: "finite", value });

test("window: shape, range and ok", () => {
  assert.deepEqual(judge("window", {
    text_error: false, part_count: 2,
    hour_error: false, minute_error: false,
    hour: "8", minute: "5",
  }), { outcome: "ok", hour: 8, minute: 5 });
  assert.equal(judge("window", {
    text_error: false, part_count: 1,
    hour_error: false, minute_error: false, hour: "", minute: "",
  }).outcome, "bad_shape");
  assert.equal(judge("window", {
    text_error: false, part_count: 2,
    hour_error: true, minute_error: false, hour: "", minute: "5",
  }).outcome, "bad_shape");
  assert.equal(judge("window", {
    text_error: false, part_count: 2,
    hour_error: false, minute_error: false, hour: "24", minute: "0",
  }).outcome, "bad_range");
  assert.equal(judge("window", {
    text_error: false, part_count: 2,
    hour_error: false, minute_error: false, hour: "8", minute: "-1",
  }).outcome, "bad_range");
  assert.deepEqual(judge("window", {
    text_error: true, part_count: 0,
    hour_error: false, minute_error: false, hour: "", minute: "",
  }), { outcome: "error", fact: "text", index: -1 });
});

test("cost_limit: none, bool, numeric, bounds, nan passes", () => {
  const base = {
    eq_error: false, eq_empty: false, is_none: false, is_bool: false,
    float_error_kind: "", value: num(1.5),
  };
  assert.equal(judge("cost_limit", { ...base, is_none: true }).outcome, "none");
  assert.equal(judge("cost_limit", { ...base, eq_empty: true }).outcome, "none");
  assert.equal(judge("cost_limit", { ...base, is_bool: true }).outcome, "bad_bool");
  assert.equal(judge("cost_limit", {
    ...base, float_error_kind: "value", value: null,
  }).outcome, "bad_numeric");
  assert.deepEqual(judge("cost_limit", {
    ...base, float_error_kind: "overflow", value: null,
  }), { outcome: "error", fact: "float", index: -1 });
  assert.equal(judge("cost_limit", { ...base, value: num(-1) }).outcome, "negative");
  assert.equal(judge("cost_limit", { ...base, value: num(1e9 + 1) }).outcome, "too_big");
  assert.equal(judge("cost_limit", { ...base, value: num(1e9) }).outcome, "ok");
  assert.equal(judge("cost_limit", {
    ...base, value: { kind: "nan" },
  }).outcome, "ok");
  assert.equal(judge("cost_limit", {
    ...base, value: { kind: "inf", sign: 1 },
  }).outcome, "too_big");
  assert.equal(judge("cost_limit", {
    ...base, value: { kind: "inf", sign: -1 },
  }).outcome, "negative");
});

test("cost_period: probe selection", () => {
  assert.deepEqual(judge("cost_period", { text_error: false, probe: 1 }),
    { outcome: "ok", period: "week" });
  assert.equal(judge("cost_period", { text_error: false, probe: -1 }).outcome, "bad_period");
  assert.equal(judge("cost_period", { text_error: true, probe: -1 }).outcome, "error");
});

test("trigger: email presence, calendar mode and minutes", () => {
  const field = (present: boolean) => ({ error: false, present });
  assert.equal(judge("trigger", {
    kind: "email",
    fields: [field(false), field(true), field(false)],
  }).outcome, "ok_email");
  assert.equal(judge("trigger", {
    kind: "email",
    fields: [field(false), field(false), field(false)],
  }).outcome, "empty_trigger");
  assert.deepEqual(judge("trigger", {
    kind: "email",
    fields: [field(true), { error: true, present: false }, field(false)],
  }), { outcome: "error", fact: "field", index: 1 });
  assert.deepEqual(judge("trigger", {
    kind: "calendar", mode_error: false, mode_probe: 0,
    minutes_kind: "int", minutes_value: "15",
  }), { outcome: "ok_calendar_before", minutes: 15 });
  assert.equal(judge("trigger", {
    kind: "calendar", mode_error: false, mode_probe: 0,
    minutes_kind: "int", minutes_value: "10081",
  }).outcome, "bad_minutes");
  assert.equal(judge("trigger", {
    kind: "calendar", mode_error: false, mode_probe: 0,
    minutes_kind: "bool", minutes_value: "",
  }).outcome, "bad_minutes");
  assert.equal(judge("trigger", {
    kind: "calendar", mode_error: false, mode_probe: 1,
    minutes_kind: "missing", minutes_value: "",
  }).outcome, "ok_calendar_on_create");
  assert.equal(judge("trigger", {
    kind: "calendar", mode_error: false, mode_probe: -1,
    minutes_kind: "missing", minutes_value: "",
  }).outcome, "bad_mode");
  assert.equal(judge("trigger", { kind: "other" }).outcome, "ok_other");
});

function step(over: Record<string, unknown> = {}) {
  return {
    is_dict: true, conv_error_fact: "",
    title_present: true, what_present: true,
    assignee_probe: 0, risk_probe: 0, targets_ok: true,
    ...over,
  };
}

test("plan_steps: count, per-step checks in order, ok", () => {
  assert.equal(judge("plan_steps", {
    is_list: false, length: 0, items: [],
  }).outcome, "empty_steps");
  assert.equal(judge("plan_steps", {
    is_list: true, length: 0, items: [],
  }).outcome, "empty_steps");
  assert.equal(judge("plan_steps", {
    is_list: true, length: 51, items: [],
  }).outcome, "too_many_steps");
  assert.deepEqual(judge("plan_steps", {
    is_list: true, length: 2,
    items: [step(), step({ title_present: false })],
  }), { outcome: "bad_step", index: 1, kind: "no_title" });
  assert.deepEqual(judge("plan_steps", {
    is_list: true, length: 1, items: [step({ assignee_probe: -1 })],
  }), { outcome: "bad_step", index: 0, kind: "bad_assignee" });
  assert.deepEqual(judge("plan_steps", {
    is_list: true, length: 1, items: [step({ targets_ok: false })],
  }), { outcome: "bad_step", index: 0, kind: "bad_targets" });
  assert.deepEqual(judge("plan_steps", {
    is_list: true, length: 1,
    items: [step({ conv_error_fact: "bot_id" })],
  }), { outcome: "error", fact: "bot_id", index: 0 });
  assert.equal(judge("plan_steps", {
    is_list: true, length: 2, items: [step(), step()],
  }).outcome, "ok");
});

test("e6: none, non-dict, condition probe, ok", () => {
  const key = (present: boolean, over: Record<string, unknown> = {}) => ({
    present, error: false, probe: -1, ...over,
  });
  const keys = {
    skip_next: key(false), condition: key(false), chain_to: key(false),
    notify: key(false), quiet: key(false),
  };
  assert.equal(judge("e6", { is_none: true, is_dict: false, keys }).outcome, "ok");
  assert.equal(judge("e6", { is_none: false, is_dict: false, keys }).outcome, "bad_e6");
  assert.equal(judge("e6", {
    is_none: false, is_dict: true,
    keys: { ...keys, condition: key(true, { probe: 1 }) },
  }).outcome, "ok");
  assert.equal(judge("e6", {
    is_none: false, is_dict: true,
    keys: { ...keys, condition: key(true, { probe: -1 }) },
  }).outcome, "bad_condition");
  assert.deepEqual(judge("e6", {
    is_none: false, is_dict: true,
    keys: { ...keys, notify: key(true, { error: true }) },
  }), { outcome: "error", fact: "notify", index: -1 });
});

test("space guard and unknown method fail closed", () => {
  assert.throws(() => dispatchRoutineConfig({
    space_id: "global_legacy", method: "window",
    params: { space_id: "other-space" },
  }));
  assert.throws(() => dispatchRoutineConfig({
    space_id: "global_legacy", method: "nope", params: {},
  }));
  assert.throws(() => dispatchRoutineConfig({
    space_id: "", method: "window", params: {},
  }));
});
