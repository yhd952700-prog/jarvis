import assert from "node:assert/strict";
import test from "node:test";
import { dispatchTeamReconcile } from "./team-reconcile-judgement.ts";

function call(params: Record<string, unknown>, space = "global_legacy") {
  return dispatchTeamReconcile({
    space_id: space, method: "team_reconcile", params,
  });
}

const rec = (over: Record<string, unknown> = {}) => ({
  row_present: true, other_present: null, title_eq: true,
  status_eq: true, assignee_id_eq: true, assignee_name_eq: true,
  space_present: true, space_eq: true, artifacts_eq: true,
  human_hold: null, last_index: 0, ...over,
});

test("diff phase field order and space short-circuit", () => {
  assert.deepEqual(call({
    phase: "diff",
    records: [
      rec({ title_eq: false, artifacts_eq: false }),
      rec({ row_present: false, other_present: true }),
      rec({ space_present: false, space_eq: null }),
    ],
    ledger: [],
  }), {
    action: "diff",
    fields: [["title", "artifacts"], null, []],
  });
});

test("classify phase targets missing then mismatched via last index", () => {
  const records = [
    rec({ row_present: false, other_present: false, last_index: 2 }),
    rec({ title_eq: false, human_hold: false, last_index: 1 }),
    rec({ row_present: false, other_present: false, last_index: 2 }),
  ];
  assert.deepEqual(call({ phase: "classify", records, ledger: [] }), {
    action: "classify", targets: [2, 2, 1],
  });
});

test("report phase counts, zero_diff, samples capped, failures capped", () => {
  const records = [
    rec({ last_index: 0 }),
    rec({ row_present: false, other_present: false, last_index: 1 }),
    rec({ title_eq: false, human_hold: true, last_index: 2 }),
  ];
  const ledger = [
    { in_records: true, rank: 0 },
    { in_records: false, rank: 1 },
  ];
  assert.deepEqual(call({
    phase: "report", records, ledger, apply: true,
    outcomes: [false], cap_raw: 1,
  }), {
    action: "report", apply: true, store_total: 3,
    ledger_team_total: 2, matched: 1, missing_in_ledger: 1,
    mismatched: 0, conflicts: 0, orphans_in_ledger: 1,
    manual_override: 1, applied: 0, failure_total: 1,
    failure_positions: [0], zero_diff: false,
    samples: {
      missing_in_ledger: [1], mismatched: [], conflicts: [],
      orphans_in_ledger: [1], manual_override: [2],
    },
  });
});

test("space guard and bad facts fail closed", () => {
  assert.throws(() => call({
    phase: "diff", records: [], ledger: [],
    team_reconcile_space_id: "other",
  }), /space does not match/);
  assert.throws(() => call({
    phase: "diff", records: [rec({ title_eq: "yes" })], ledger: [],
  }), /not boolean/);
});
