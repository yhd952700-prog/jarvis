import assert from "node:assert/strict";
import test from "node:test";

import { dispatchReminderSettings } from "./reminder-settings-judgement.ts";

function call(method: string, params: Record<string, unknown> = {}) {
  return dispatchReminderSettings({
    space_id: "global_legacy",
    method,
    params,
  });
}

test("plans preserve validation order", () => {
  assert.deepEqual(call("settings_plan"), {
    steps: ["quiet_enabled", "quiet_start", "quiet_end", "threshold", "snooze", "shape"],
  });
  assert.deepEqual(call("update_plan"), {
    steps: [
      "unknown", "quiet_enabled", "quiet_start", "quiet_end",
      "quiet_start_minutes", "quiet_end_minutes",
      "missed_threshold_minutes", "missed_threshold_hours",
      "snooze_minutes", "outcome",
    ],
  });
});

test("setting_minutes range and conversion errors", () => {
  assert.deepEqual(
    call("setting_minutes", { fact: { value: "1380" }, minimum: 0, maximum: 1439 }),
    { action: "ok", value: 1380 },
  );
  assert.deepEqual(
    call("setting_minutes", { fact: { value: "1440" }, minimum: 0, maximum: 1439 }),
    { action: "raise_range", value: "1440" },
  );
  assert.deepEqual(
    call("setting_minutes", { fact: { error: "value" }, minimum: 0, maximum: 1439 }),
    { action: "raise_int" },
  );
  assert.deepEqual(
    call("setting_minutes", { fact: { error: "other" }, minimum: 0, maximum: 1439 }),
    { action: "raise", source: "int" },
  );
});

test("parse_hhmm and hhmm", () => {
  assert.deepEqual(
    call("parse_hhmm", {
      parts: 2, hour: { value: "23" }, minute: { value: "5" },
    }),
    { action: "ok", value: 1385 },
  );
  assert.deepEqual(
    call("parse_hhmm", { parts: 3 }),
    { action: "raise_format" },
  );
  assert.deepEqual(
    call("parse_hhmm", {
      parts: 2, hour: { value: "24" }, minute: { value: "0" },
    }),
    { action: "raise_invalid" },
  );
  assert.deepEqual(call("hhmm", { fact: { value: "1385" } }), {
    action: "ok", text: "23:05",
  });
  assert.deepEqual(call("hhmm", { fact: { value: "-1" } }), {
    action: "ok", text: "-1:59",
  });
});

test("truthy and quiet_enabled update", () => {
  assert.deepEqual(call("truthy", { normalized: "enabled" }), { value: true });
  assert.deepEqual(call("truthy", { normalized: "off" }), { value: false });
  assert.deepEqual(
    call("quiet_enabled", { present: true, is_bool: true, bool_value: false }),
    { action: "set", value: "0" },
  );
  assert.deepEqual(
    call("quiet_enabled", { present: true, is_bool: false, normalized: "off" }),
    { action: "set", value: "0" },
  );
  assert.deepEqual(
    call("quiet_enabled", { present: true, is_bool: false, normalized: "maybe" }),
    { action: "check_truthy" },
  );
  assert.deepEqual(call("quiet_enabled", { present: false }), { action: "skip" });
});

test("unknown keys and outcome", () => {
  assert.deepEqual(call("unknown", { allowed_index: [0, -1, 7, -1] }), {
    action: "error", unknown: [1, 3],
    allowed_sorted: [6, 5, 0, 2, 4, 1, 3, 7],
  });
  assert.deepEqual(call("unknown", { allowed_index: [0, 7] }), { action: "ok" });
  assert.deepEqual(call("outcome", { updates: 0 }), { action: "noop" });
  assert.deepEqual(call("outcome", { updates: 2 }), { action: "updated" });
});

test("missed hours conversion python round", () => {
  assert.deepEqual(
    call("missed_hours", { fact: { value: 1.5 } }),
    { action: "ok", value: 90 },
  );
  assert.deepEqual(
    call("missed_hours", { fact: { value: 0 } }),
    { action: "raise_range" },
  );
  assert.deepEqual(
    call("missed_hours", { fact: { value: 168.1 } }),
    { action: "raise_range" },
  );
  assert.deepEqual(
    call("missed_hours", { fact: { error: "value" } }),
    { action: "raise_float" },
  );
  // round(0.025*60)=round(1.5)=2; round(0.075*60) float is 4.5 -> 4 half-even
  assert.deepEqual(
    call("missed_hours", { fact: { value: 0.075 } }),
    { action: "ok", value: 4 },
  );
});

test("settings shape", () => {
  assert.deepEqual(
    call("shape", {
      quiet_enabled: true, start: 1380, end: 420, threshold: 360, snooze: 10,
    }),
    {
      quiet_enabled: true, quiet_start: "23:00", quiet_end: "07:00",
      quiet_start_minutes: 1380, quiet_end_minutes: 420,
      missed_threshold_minutes: 360, missed_threshold_hours: 6,
      snooze_minutes: 10, quiet_text: "勿扰 23:00–07:00",
    },
  );
  assert.deepEqual(
    call("shape", {
      quiet_enabled: false, start: 0, end: 1439, threshold: 95, snooze: 1,
    }).quiet_text,
    "勿扰已关闭",
  );
});

test("space guard refuses mismatched payload space", () => {
  assert.throws(
    () => call("outcome", { updates: 1, space_id: "other" }),
    /space/,
  );
});
