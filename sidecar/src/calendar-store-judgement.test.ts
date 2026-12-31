import assert from "node:assert/strict";
import test from "node:test";
import { CalendarStoreCoreError, dispatchCalendarStore }
  from "./calendar-store-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchCalendarStore(
    { space_id: "acct1", method: "add", params });
}

test("validate and account-set verdicts", () => {
  assert.deepEqual(call({ phase: "validate",
    title_empty: true, end_before_start: true }),
    { action: "refuse_title" });
  assert.deepEqual(call({ phase: "validate",
    title_empty: false, end_before_start: true }),
    { action: "refuse_range" });
  assert.deepEqual(call({ phase: "account_set",
    filtered: true, account_count: 0 }),
    { action: "empty" });
  assert.deepEqual(call({ phase: "account_set",
    filtered: false, account_count: 0 }),
    { action: "proceed" });
});

test("upsert convergence and import skip", () => {
  assert.deepEqual(call({ phase: "upsert",
    uid_empty: true, match_count: 0 }),
    { action: "insert_new" });
  assert.deepEqual(call({ phase: "upsert",
    uid_empty: false, match_count: 0 }),
    { action: "insert" });
  assert.deepEqual(call({ phase: "upsert",
    uid_empty: false, match_count: 3 }),
    { action: "update_keep", extra_count: 2 });
  assert.deepEqual(call({ phase: "import_row",
    summary_empty: false, has_dtstart: true,
    inverted: true }), { action: "skip" });
  assert.deepEqual(call({ phase: "import_row",
    summary_empty: false, has_dtstart: true,
    inverted: false }), { action: "proceed" });
});

test("space mismatch and unknown method refuse", () => {
  assert.throws(() => dispatchCalendarStore({
    space_id: "a1", method: "add",
    params: { phase: "validate", title_empty: false,
      end_before_start: false, space_id: "a2" },
  }), CalendarStoreCoreError);
  assert.throws(() => dispatchCalendarStore({
    space_id: "a1", method: "nope", params: {},
  }), CalendarStoreCoreError);
});
