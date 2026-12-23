import assert from "node:assert/strict";
import test from "node:test";
import {
  dispatchActivityRows,
} from "./activity-rows-judgement.ts";

function call(params: Record<string, unknown>, space = "global_legacy") {
  return dispatchActivityRows({
    space_id: space, method: "activity_rows", params,
  });
}

test("builtin label and toolkit mapping", () => {
  const describe = call({
    phase: "describe", hit: true, name: "Bash", classes: null,
  });
  assert.equal(describe.kind, "builtin");
  assert.equal(describe.label, "Ran a command");
  assert.equal(describe.label_key, "activity.tool.ranCommand");
  const toolkit = call({ phase: "toolkit", hit: true, slug: "TWITTER" });
  assert.equal(toolkit.name, "X");
  const fallback = call({ phase: "toolkit", hit: false, slug: null });
  assert.equal(fallback.kind, "fallback");
});

test("humanize spacing plan", () => {
  // sendEmail_now -> classes s e n d E m a i l _ n o w
  const verdict = call({
    phase: "humanize",
    classes: [2, 2, 2, 2, 3, 2, 2, 2, 2, 1, 2, 2, 2],
  });
  assert.deepEqual(verdict.units, [0, 1, 2, 3, -1, 4, 5, 6, 7, 8, -1, 10, 11, 12]);
  assert.equal(verdict.empty, false);
  const blank = call({ phase: "humanize", classes: [1, 1, 1] });
  assert.equal(blank.empty, true);
  const describe = call({
    phase: "describe", hit: false, name: null,
    classes: [2, 2, 1, 2],
  });
  assert.equal(describe.kind, "humanize");
  assert.deepEqual(describe.units, [0, 1, -1, 3]);
});

test("row outcome validation and conditional slots", () => {
  const valid = call({
    phase: "row_validate", outcome_matches: [true],
  });
  assert.equal(valid.valid, true);
  const invalid = call({
    phase: "row_validate",
    outcome_matches: [false, false, false, false, false, false],
  });
  assert.equal(invalid.valid, false);
  const row = call({
    phase: "row",
    label_key_truthy: true,
    app_key_truthy: false,
    turn_id_truthy: false,
    request_id_truthy: true,
    summary_truthy: false,
  });
  assert.deepEqual(row.slots, [
    "at", "threadId", "tool", "app", "label", "outcome",
    "labelKey", "requestId",
  ]);
});

test("employee rows outcome mapping and seq clamp", () => {
  const verdict = call({
    phase: "employee",
    no_event: false,
    tasks: [
      { status_hit: true, status: "completed", request_id_truthy: true },
      { status_hit: true, status: "queued", request_id_truthy: false },
      { status_hit: false, status: null, request_id_truthy: true },
    ],
    activity_truthy: true,
    summary_truthy: true,
    seq_text: "7",
  });
  assert.equal(verdict.state_kind, "snapshot");
  assert.equal(verdict.seq, "7");
  const rows = verdict.rows as Array<Record<string, unknown>>;
  assert.deepEqual(rows.map((row) => row.outcome), [
    "ran", "waiting", "running", "running",
  ]);
  assert.equal(rows[0].label, "Ran a subagent");
  assert.deepEqual(
    (rows[1].slots as string[]).includes("requestId"), false);
  assert.equal(rows[3].kind, "activity");

  const offline = call({
    phase: "employee",
    no_event: true,
    tasks: [],
    activity_truthy: null,
    summary_truthy: null,
    seq_text: "-3",
  });
  assert.equal(offline.state_kind, "offline");
  assert.equal(offline.seq, "0");
  assert.deepEqual(offline.rows, []);
});

test("space guard and bad facts fail closed", () => {
  assert.throws(
    () => call({ phase: "humanize", classes: [], space_id: "other" }),
    /space/);
  assert.throws(
    () => call({ phase: "describe", hit: true, name: "Nope" }),
    /known tool/);
  assert.throws(
    () => call({
      phase: "employee", no_event: true,
      tasks: [{ status_hit: false, status: null,
        request_id_truthy: false }],
      activity_truthy: null, summary_truthy: null, seq_text: "0",
    }),
    /offline/);
});
