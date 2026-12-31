import assert from "node:assert/strict";
import test from "node:test";

import { dispatchDailyBrief } from "./daily-brief-judgement.ts";

function call(params: Record<string, unknown>, method: string) {
  return dispatchDailyBrief({
    space_id: "global_legacy", method, params,
  });
}

test("email gate and messages", () => {
  assert.equal(call({ status_error: true, connected: false },
    "email_gate").action, "error");
  const degraded = call({ status_error: false, connected: false },
    "email_gate");
  assert.equal(degraded.action, "not_connected");
  assert.equal(degraded.status, "degraded");
  assert.equal(degraded.detail, "mailbox_not_connected");
  assert.equal(call({ status_error: false, connected: true },
    "email_gate").action, "fetch");
  assert.equal(call({ fetch_error: true, count: 0 },
    "email_messages").action, "error");
  assert.equal(call({ fetch_error: false, count: 0 },
    "email_messages").action, "empty");
  const many = call({ fetch_error: false, count: 8 }, "email_messages");
  assert.equal(many.action, "list");
  assert.deepEqual(many.selected, [0, 1, 2, 3, 4]);
  assert.equal(many.overflow, 3);
});

test("calendar and hot gates", () => {
  assert.equal(call({ error: true, count: 2 }, "calendar").action,
    "error");
  assert.equal(call({ error: false, count: 0 }, "calendar").action,
    "empty");
  assert.deepEqual(call({ error: false, count: 3 }, "calendar").selected,
    [0, 1, 2]);
  assert.equal(call({ enabled_error: true, enabled: false },
    "hot_gate").action, "error");
  const off = call({ enabled_error: false, enabled: false }, "hot_gate");
  assert.equal(off.action, "disabled");
  assert.equal(off.detail, "web_research_disabled");
  assert.equal(call({ enabled_error: false, enabled: true },
    "hot_gate").action, "search");
  assert.equal(call({ search_error: true, ok: false, count: 0 },
    "hot_report").action, "error");
  const none = call({ search_error: false, ok: true, count: 0 },
    "hot_report");
  assert.equal(none.action, "no_sources");
  assert.equal(none.status, "degraded");
  assert.equal(call({ search_error: false, ok: false, count: 3 },
    "hot_report").action, "no_sources");
  const ok = call({ search_error: false, ok: true, count: 7 },
    "hot_report");
  assert.equal(ok.action, "list");
  assert.deepEqual(ok.selected, [0, 1, 2, 3, 4]);
});

test("todos plan and assemble", () => {
  const todos = call({
    digest_error: false, digest_count: 3, digest_title_first: true,
    reminder_error: false, reminder_count: 2,
  }, "todos");
  assert.equal(todos.status, "ok");
  assert.deepEqual(todos.plan, [
    { kind: "digest", index: 1 }, { kind: "digest", index: 2 },
    { kind: "reminder", index: 0 }, { kind: "reminder", index: 1 },
  ]);
  const bothBad = call({
    digest_error: true, digest_count: 0, digest_title_first: false,
    reminder_error: true, reminder_count: 0,
  }, "todos");
  assert.equal(bothBad.status, "error");
  assert.equal(bothBad.detail_source, "digest");
  assert.deepEqual(bothBad.plan, [
    { kind: "digest_error" }, { kind: "reminder_error" },
  ]);
  const empty = call({
    digest_error: false, digest_count: 1, digest_title_first: true,
    reminder_error: false, reminder_count: 0,
  }, "todos");
  assert.deepEqual(empty.plan, [{ kind: "empty" }]);
  const assembled = call({ weekday: 2 }, "assemble");
  assert.deepEqual(assembled.section_order,
    ["email", "calendar", "hot", "todos"]);
  assert.equal(assembled.weekday, 2);
  assert.throws(() => call({ weekday: 2, space_id: "other" },
    "assemble"), /space/);
});
