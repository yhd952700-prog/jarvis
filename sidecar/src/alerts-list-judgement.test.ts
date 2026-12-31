// Alerts list judgement core tests (dual274 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  AlertsListCoreError,
  dispatchAlertsList,
} from "./alerts-list-judgement.ts";

test("alerts recent selection, counts and message", () => {
  const out = dispatchAlertsList({
    space_id: "global_legacy",
    method: "list",
    params: {
      phase: "alerts",
      firing_count: "1",
      rows: [
        { fired_kind: "float", fired_value: "10.5" },
        { fired_kind: "zero", fired_value: null },
        { fired_kind: "int", fired_value: "20" },
        { fired_kind: "float", fired_value: "10.5" },
      ],
    },
  }) as Record<string, unknown>;
  assert.equal(out.count, "4");
  assert.equal(out.firing_count, "1");
  assert.deepEqual(out.recent_indices, [2, 0, 3, 1]);
  assert.equal(out.status_label, "正在告警");
  assert.equal(
    out.user_message, "当前有 4 条告警记录，其中 1 条正在触发");
});

test("empty alerts message and rules verdict", () => {
  const empty = dispatchAlertsList({
    space_id: "global_legacy",
    method: "list",
    params: { phase: "alerts", firing_count: "0", rows: [] },
  }) as Record<string, unknown>;
  assert.equal(empty.status_label, "正常");
  assert.equal(empty.user_message, "当前没有告警");
  const rules = dispatchAlertsList({
    space_id: "global_legacy",
    method: "list",
    params: {
      phase: "rules",
      rows: [
        { enabled_status: true, enabled_message: false,
          severity_code: 2, severity_message_code: -1 },
        { enabled_status: false, enabled_message: true,
          severity_code: -1, severity_message_code: 3 },
      ],
    },
  }) as Record<string, unknown>;
  assert.equal(rules.count, "2");
  const rows = rules.rows as Record<string, unknown>[];
  assert.equal(rows[0].status_label, "已启用");
  assert.equal(rows[0].severity_label_code, 2);
  assert.equal(rows[0].severity_message_label_code, 0);
  assert.equal(rows[0].user_message_suffix, "未启用");
  assert.equal(rows[1].status_label, "未启用");
  assert.equal(rows[1].severity_label_code, 0);
  assert.equal(rows[1].severity_message_label_code, 3);
  assert.equal(rows[1].user_message_suffix, "已启用");
});

test("payload space claim refused", () => {
  assert.throws(
    () => dispatchAlertsList({
      space_id: "global_legacy",
      method: "list",
      params: {
        phase: "alerts", space_id: "other",
        firing_count: "0", rows: [],
      },
    }),
    AlertsListCoreError);
});
