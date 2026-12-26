import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchEmailRules,
  EmailRulesCoreError,
} from "./email-rules-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchEmailRules({
    space_id: "global_legacy",
    method: "email_rules",
    params,
  });
}

test("enabled switch and mailbox variants", () => {
  assert.deepEqual(
    call({ phase: "enabled", matches: [false, true, false, false] }),
    { action: "ok", enabled: true });
  assert.deepEqual(
    call({
      phase: "enabled",
      matches: [false, false, false, false],
    }),
    { action: "ok", enabled: false });
  assert.deepEqual(call({
    phase: "mailbox", connected: false,
    matches: [true, false, false, false],
  }), {
    action: "ok", variant: "not_connected", rules_enabled: true,
  });
  assert.deepEqual(call({
    phase: "mailbox", connected: true,
    matches: [false, false, false, false],
    matches2: [false, false, true, false],
  }), {
    action: "ok", variant: "connected_off", rules_enabled: true,
  });
  assert.throws(
    () => call({ phase: "enabled", matches: [true] }),
    EmailRulesCoreError);
});

test("from_dict defaults and replay order", () => {
  const rows = [
    { truthy: true }, { truthy: false }, { truthy: true },
    { truthy: false }, { truthy: false }, { truthy: false },
    { truthy: false }, { truthy: true },
  ];
  assert.deepEqual(call({ phase: "from_dict", rows }), {
    action: "ok",
    sources: [
      "value", "empty", "value", "empty",
      "empty", "empty", "default", "value",
    ],
  });
  rows[2] = { truthy: false, ref: 1 } as never;
  rows[5] = { truthy: false, ref: 0 } as never;
  assert.deepEqual(call({ phase: "from_dict", rows }),
    { action: "replay", ref: 1 });
});

test("load selection and add gates", () => {
  assert.deepEqual(call({ phase: "load_rules", shape: 0 }),
    { action: "ok", include: [] });
  assert.deepEqual(call({
    phase: "load_rules", shape: 2,
    is_dict: [true, false, true],
  }), { action: "ok", include: [0, 2] });
  assert.deepEqual(call({ phase: "add_id", id_present: false }),
    { action: "ok", generate: true });
  assert.deepEqual(
    call({ phase: "add_action", matches: [false, false] }),
    { action: "raise_action" });
  assert.deepEqual(
    call({ phase: "add_action", matches: [false, true] }),
    { action: "ok" });
  assert.deepEqual(call({ phase: "add_regex", present: true }),
    { action: "ok", compile: true });
});

test("match AND conditions and no-condition rule", () => {
  assert.deepEqual(call({
    phase: "match", enabled: true,
    conditions: [
      { present: false, contained: false },
      { present: false, contained: false },
    ],
  }), { action: "ok", matched: false });
  assert.deepEqual(call({
    phase: "match", enabled: true,
    conditions: [
      { present: true, contained: true },
      { present: true, contained: false },
    ],
  }), { action: "ok", matched: false });
  assert.deepEqual(call({
    phase: "match", enabled: true,
    conditions: [{ present: true, contained: true }],
  }), { action: "ok", matched: true });
  assert.deepEqual(call({
    phase: "match", enabled: false, conditions: [],
  }), { action: "ok", matched: false });
});

test("summary states and seen cap", () => {
  assert.deepEqual(call({ phase: "process_none" }), {
    action: "ok", matched: false,
    summary_status: "not_applicable",
  });
  assert.deepEqual(call({
    phase: "process_summary", needs_summary: true, summary_state: 0,
  }), {
    action: "ok", summary_status: "unavailable_no_model",
    step_variant: "wait_model", goal_suffix: "pending",
  });
  assert.deepEqual(call({
    phase: "process_summary", needs_summary: false, summary_state: 0,
  }), {
    action: "ok", summary_status: "not_requested",
    step_variant: "follow_up", goal_suffix: "none",
  });
  assert.deepEqual(call({ phase: "seen_load", shape: 1 }),
    { action: "ok", count: 0 });
  assert.deepEqual(call({ phase: "seen_save", count: 503 }),
    { action: "ok", start: 3 });
  assert.deepEqual(call({ phase: "seen_save", count: 3 }),
    { action: "ok", start: 0 });
});

test("poll gates, skip and counts; space claim guard", () => {
  assert.deepEqual(call({ phase: "poll_gate", enabled: false }),
    { action: "ok", ran: false, reason: "disabled" });
  assert.deepEqual(call({
    phase: "poll_gate", enabled: true, configured: false,
  }), { action: "ok", ran: false, reason: "not_configured" });
  assert.deepEqual(call({
    phase: "poll_gate", enabled: true, configured: true,
  }), { action: "ok", ran: true, reason: "run" });
  assert.deepEqual(call({
    phase: "poll_message", id_present: true, in_seen: true,
  }), { action: "ok", skip: true });
  assert.deepEqual(call({
    phase: "poll_message", id_present: true, in_seen: false,
  }), { action: "ok", skip: false });
  assert.deepEqual(call({
    phase: "poll_done", fetched: 5, processed: 3, matched: 1,
  }), {
    action: "ok", fetched: 5, processed: 3, matched: 1,
    save_seen: true,
  });
  assert.throws(() => dispatchEmailRules({
    space_id: "global_legacy",
    method: "email_rules",
    params: { phase: "enabled", matches: [], space_id: "s1" },
  }), EmailRulesCoreError);
  assert.throws(() => dispatchEmailRules({
    space_id: "",
    method: "email_rules",
    params: { phase: "enabled", matches: [] },
  }), EmailRulesCoreError);
});
