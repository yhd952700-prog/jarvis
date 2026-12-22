import assert from "node:assert/strict";
import test from "node:test";

import { dispatchRemindersCli } from "./reminders-cli-judgement.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchRemindersCli({ space_id: "global_legacy", method, params });
}

const key = (rank: number) => ({ kind: "str", rank, num: null, error: null });
const intFact = (value: string) => ({ value, error: null });
const item = (created: number, id: number, extra: Record<string, unknown> = {}) => ({
  created: key(created), idkey: key(id),
  status_cancelled: false, status_cancelled_error: null,
  status_completed: false, status_completed_error: null,
  status_active: true, status_active_error: null,
  missed_truthy: false, missed_truthy_error: null,
  delivered_truthy: false, delivered_truthy_error: null,
  missed_int: intFact("0"), delivered_int: intFact("0"),
  repeat_daily: false, repeat_daily_error: null,
  repeat_weekly: false, repeat_weekly_error: null,
  hour_int: intFact("9"), minute_int: intFact("5"),
  weekday_int: intFact("0"),
  ...extra,
});

test("list order labels counts repeat", () => {
  const verdict = call("list", { items: [
    item(0, 0),
    item(1, 0, { status_active: false, status_completed: true,
      missed_truthy: true, missed_int: intFact("2"),
      repeat_daily: true }),
    item(1, 1, { status_active: false, status_cancelled: true,
      repeat_weekly: true, weekday_int: intFact("6") }),
  ] });
  assert.equal(verdict.error, null);
  assert.deepEqual(verdict.indices, [2, 1, 0]);
  assert.deepEqual(verdict.status_labels, ["已取消", "已错过", "正常"]);
  assert.deepEqual(verdict.repeat_labels,
    ["每周日 09:05", "每天 09:05", "一次"]);
  assert.deepEqual(verdict.counts,
    { total: 3, normal: 1, missed: 1, completed: 0, cancelled: 1 });
});

test("failures dead history order slice labels", () => {
  const row = (id: string, extra: Record<string, unknown> = {}) => ({
    id_int: intFact(id), title_source: "title",
    status_unknown: false, status_unknown_error: null,
    status_missed: false, status_missed_error: null,
    ack_done: false, ack_done_error: null,
    ack_snoozed: false, ack_snoozed_error: null,
    ...extra,
  });
  const failures = call("failures", {
    limit_index: "2", limit_error: null,
    rows: [row("1"), row("3", { status_unknown: true,
      title_source: "digest" }), row("2")],
  });
  assert.deepEqual(failures.indices, [1, 2]);
  assert.deepEqual(failures.status_labels, ["结果不明", "投递失败"]);
  assert.deepEqual(failures.title_sources, ["digest", "title"]);
  const history = call("history", {
    limit_index: "-1", limit_error: null,
    rows: [row("1", { ack_done: true }),
      row("2", { status_missed: true, ack_snoozed: true })],
  });
  assert.deepEqual(history.indices, [1]);
  assert.deepEqual(history.status_labels, ["已错过"]);
  assert.deepEqual(history.ack_labels, ["稍后提醒"]);
  const dead = call("dead", {
    limit_index: "10", limit_error: null,
    jobs: [
      { keep_job: true, keep_job_error: null, user_ok: true,
        user_error: null, title_source: "payload",
        dead_key: key(0) },
      { keep_job: false, keep_job_error: null, user_ok: true,
        user_error: null, title_source: "payload",
        dead_key: key(2) },
      { keep_job: true, keep_job_error: null, user_ok: true,
        user_error: null, title_source: "digest_default",
        dead_key: key(1) },
    ],
  });
  assert.deepEqual(dead.indices, [2, 0]);
  assert.deepEqual(dead.title_sources, ["digest_default", "payload"]);
});

test("limit gate and space guard", () => {
  assert.deepEqual(call("limit", { value: intFact("3") }),
    { error: null, value: "3" });
  assert.equal(call("limit", { value: intFact("0") }).error,
    "limit_not_positive");
  assert.equal(call("limit", {
    value: { value: null, error: "ValueError" } }).error, "ValueError");
  assert.throws(() => call("list", { space_id: "other", items: [] }),
    /space/);
});
