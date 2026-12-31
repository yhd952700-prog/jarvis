import assert from "node:assert/strict";
import test from "node:test";

import { dispatchMorningBriefing } from "./morning-briefing-judgement.ts";

function call(params: Record<string, unknown>, method = "briefing") {
  return dispatchMorningBriefing({
    space_id: "global_legacy", method, params,
  });
}

const base = {
  weekday: 2,
  routines_error: false,
  routines: [],
  reminders_error: false,
  reminders: [],
  calendar_error: false,
  calendar_count: 0,
  approvals_error: false,
  approvals_count_truthy: false,
  approvals_titles_truthy: false,
  approvals_titles_count: 0,
};

test("empty day and degraded sections", () => {
  const empty = call({ ...base });
  assert.equal(empty.empty_day, true);
  assert.deepEqual(empty.section_order, []);
  const degraded = call({
    ...base, reminders_error: true, approvals_error: true,
  });
  assert.equal(degraded.empty_day, false);
  assert.deepEqual(degraded.section_order, ["reminders", "approvals"]);
  assert.equal(degraded.reminder_degraded, true);
  assert.equal(degraded.approvals_degraded, true);
});

test("routine counts, failed top5, due sort", () => {
  const runs = Array.from({ length: 7 }, (_, i) => ({
    index: i, started_is_number: true, in_yesterday: true,
    status_success: i === 0, status_failed: i > 0,
    name_source: 0, reason_source: 0,
  }));
  const verdict = call({
    ...base,
    routines: [
      { index: 0, enabled: true, next_is_number: true, in_today: true,
        due_rank: 1, runs_error: false, runs },
      { index: 1, enabled: true, next_is_number: true, in_today: true,
        due_rank: 0, runs_error: true, runs: [] },
      { index: 2, enabled: false, next_is_number: true, in_today: true,
        due_rank: 2, runs_error: false, runs: [] },
    ],
  });
  assert.equal(verdict.ran_ok, 1);
  assert.equal(verdict.failed_count, 6);
  assert.equal((verdict.failed_selected as unknown[]).length, 5);
  assert.deepEqual(verdict.due, [1, 0]);
  assert.equal(verdict.show_yesterday, true);
});

test("reminder kind selection and sort", () => {
  const row = (extra: Record<string, unknown>) => ({
    index: 0, kind_daily: false, kind_weekly: false,
    hour_is_int: false, minute_is_int: false,
    weekday_is_int: false, weekday_value: null,
    run_parse_ok: false, run_date_today: false, rank: 0, ...extra,
  });
  const verdict = call({
    ...base,
    reminders: [
      row({ index: 0, kind_daily: true, hour_is_int: true,
        minute_is_int: true, rank: 1 }),
      row({ index: 1, kind_weekly: true, hour_is_int: true,
        minute_is_int: true, weekday_is_int: true, weekday_value: 3,
        run_parse_ok: true, run_date_today: true, rank: 0 }),
      row({ index: 2, kind_weekly: true, hour_is_int: false,
        minute_is_int: true, run_parse_ok: true,
        run_date_today: true, rank: 0 }),
      row({ index: 3, run_parse_ok: true, run_date_today: false }),
    ],
  });
  assert.deepEqual(verdict.reminder_selected, [2, 0]);
});

test("template states and set outcome", () => {
  const states = call({
    templates: [
      { template_index: 0, match_name_present: false, routines: [
        { index: 0, action_eq: false, name_eq: false, enabled: true },
        { index: 1, action_eq: true, name_eq: false, enabled: false },
      ] },
      { template_index: 1, match_name_present: true, routines: [
        { index: 0, action_eq: true, name_eq: false, enabled: true },
      ] },
    ],
  }, "templates");
  assert.deepEqual(states.states, [
    { template_index: 0, matched: 1 },
    { template_index: 1, matched: -1 },
  ]);
  const final = call({
    rows: [
      { template_index: 0, matched: 1, enabled: false },
      { template_index: 1, matched: -1, enabled: false },
    ],
  }, "template_states");
  assert.deepEqual(final.states, [
    { template_index: 0, matched: 1, state: "disabled" },
    { template_index: 1, matched: -1, state: "not_created" },
  ]);
  const set = (extra: Record<string, unknown>) => call({
    template_eq: [false, true], enabled_truthy: true,
    match_name_present: false, routines: [], ...extra,
  }, "template_set");
  assert.equal(set({}).action, "create_then_update");
  assert.equal(set({ enabled_truthy: false }).action, "not_created");
  assert.equal(set({ template_eq: [false, false] }).action,
    "unknown_template");
  assert.equal(set({ routines: [
    { index: 0, action_eq: true, name_eq: false, enabled: true },
  ] }).action, "update_only");
  assert.throws(() => call({ ...base, space_id: "other" }), /space/);
});
