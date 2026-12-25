import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchRssSubscription,
  RssSubscriptionCoreError,
} from "./rss-subscription-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchRssSubscription({
    space_id: "s1",
    method: "rss_subscription",
    params,
  });
}

test("space and interval gates", () => {
  assert.deepEqual(
    call({ phase: "space", space_empty: true }),
    { action: "refuse_space" });
  assert.deepEqual(
    call({ phase: "space", space_empty: false }),
    { action: "ok" });
  assert.deepEqual(
    call({
      phase: "interval",
      interval_error: true, interval_value: 0,
    }),
    { action: "raise", source: "interval_probe" });
  assert.deepEqual(
    call({
      phase: "interval",
      interval_error: false, interval_value: 299,
    }),
    { action: "refuse_interval_range" });
  assert.deepEqual(
    call({
      phase: "interval",
      interval_error: false, interval_value: 604800,
    }),
    { action: "ok", interval: 604800 });
});

test("add gate order and truncation", () => {
  const base = {
    phase: "add_gate",
    name_empty: false, name_length: 120,
    url_error: false,
    interval_error: false, interval_value: 3600,
    enabled: true,
  };
  assert.deepEqual(call(base), {
    action: "ok", name_keep: 80,
    interval: 3600, enabled: true,
  });
  // Name precedes URL, URL precedes interval.
  assert.deepEqual(
    call({ ...base, name_empty: true, url_error: true }),
    { action: "refuse_name" });
  assert.deepEqual(
    call({ ...base, url_error: true, interval_value: 1 }),
    { action: "raise", source: "url_probe" });
});

test("cap counts only same Space", () => {
  assert.deepEqual(
    call({
      phase: "add_cap",
      space_eq: Array(199).fill(true).concat([false, false]),
    }),
    { action: "ok" });
  assert.deepEqual(
    call({ phase: "add_cap", space_eq: Array(200).fill(true) }),
    { action: "refuse_cap" });
  // Cap fact from the Python executor overrides the 200 default.
  assert.deepEqual(
    call({ phase: "add_cap", space_eq: [true, true], cap: 2 }),
    { action: "refuse_cap" });
  assert.deepEqual(
    call({ phase: "add_cap", space_eq: [true, false], cap: 2 }),
    { action: "ok" });
  assert.deepEqual(
    call({ phase: "id_collision", matches: [false, true] }),
    { action: "ok", collision: true });
});

test("list and find selection", () => {
  assert.deepEqual(
    call({ phase: "list", space_eq: [true, false, true] }),
    { action: "ok", indices: [0, 2] });
  assert.deepEqual(
    call({
      phase: "find", space_present: true,
      id_eq: [true, true], space_eq: [false, true],
    }),
    { action: "found", index: 1 });
  assert.deepEqual(
    call({
      phase: "find", space_present: false,
      id_eq: [false, true], space_eq: [false, false],
    }),
    { action: "found", index: 1 });
  assert.deepEqual(
    call({
      phase: "find", space_present: true,
      id_eq: [true], space_eq: [false],
    }),
    { action: "refuse_missing" });
});

test("update gate and validator clearing", () => {
  const base = {
    phase: "update_gate",
    name_present: false, name_empty: false, name_length: 0,
    url_present: false, url_error: false,
    interval_present: false,
    interval_error: false, interval_value: 0,
    enabled_present: false, enabled: false,
  };
  assert.deepEqual(call(base), {
    action: "ok", name_keep: null,
    clear_validators: false, interval: null, enabled: null,
  });
  assert.deepEqual(
    call({
      ...base, name_present: true, name_length: 90,
      url_present: true,
      interval_present: true, interval_value: 900,
      enabled_present: true, enabled: true,
    }),
    {
      action: "ok", name_keep: 80,
      clear_validators: true, interval: 900, enabled: true,
    });
  assert.deepEqual(
    call({ ...base, name_present: true, name_empty: true }),
    { action: "refuse_name" });
});

test("delete cascade keeps other Space twin", () => {
  assert.deepEqual(
    call({
      phase: "delete",
      sub_id_eq: [true, true], sub_space_eq: [true, false],
      entry_id_eq: [true, true, false],
      entry_space_eq: [true, false, true],
      seen_id_eq: [true, true], seen_space_eq: [true, false],
    }),
    {
      action: "ok", index: 0,
      keep_subscriptions: [1],
      keep_entries: [1, 2],
      keep_seen: [1],
    });
  assert.deepEqual(
    call({
      phase: "delete",
      sub_id_eq: [true], sub_space_eq: [false],
      entry_id_eq: [], entry_space_eq: [],
      seen_id_eq: [], seen_space_eq: [],
    }),
    { action: "refuse_missing" });
});

test("space claim mismatch refused", () => {
  assert.throws(
    () => call({
      phase: "space", space_empty: false,
      rss_subscription_space_id: "other",
    }),
    RssSubscriptionCoreError);
});
