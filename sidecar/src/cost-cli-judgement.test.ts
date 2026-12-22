import assert from "node:assert/strict";
import test from "node:test";
import { dispatchCostCli } from "./cost-cli-judgement.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchCostCli({ space_id: "global_legacy", method, params });
}

const amt = (kind: string, value: string) => ({ kind, value });

test("overview: totals, today, category order, python round", () => {
  const out = call("overview", {
    records: [
      { amount: amt("float", "0.125"), date_code: 0, category_code: 0, category_hashable: true, date_hashable: true },
      { amount: amt("int", "2"), date_code: 1, category_code: 1, category_hashable: true, date_hashable: true },
      { amount: amt("float", "0.125"), date_code: 0, category_code: 0, category_hashable: true, date_hashable: true },
    ],
    today_code: 0,
  });
  assert.equal(out.error_kind, null);
  // total 2.25; today 0.25; category0 0.25, category1 round(int 2)=2 int
  assert.deepEqual(out.total, { kind: "float", value: "2.25" });
  assert.deepEqual(out.today, { kind: "float", value: "0.25" });
  assert.deepEqual(out.by_category, [
    { code: 0, value: { kind: "float", value: "0.25" } },
    { code: 1, value: { kind: "int", value: "2" } },
  ]);
  assert.equal(out.record_count, 3);
});

test("overview: half-even rounding and bad amount", () => {
  const out = call("overview", {
    records: [
      { amount: amt("float", "0.125"), date_code: 0, category_code: 0, category_hashable: true, date_hashable: true },
    ],
    today_code: 0,
  });
  assert.deepEqual(out.total, { kind: "float", value: "0.12" });
  const bad = call("overview", {
    records: [
      { amount: amt("bad", ""), date_code: 0, category_code: 0, category_hashable: true, date_hashable: true },
    ],
    today_code: 0,
  });
  assert.equal(bad.error_kind, "type");
});

test("breakdown: weekly grouping sorted by rank", () => {
  const rec = (amount: string, rank: number, isoYear: number, isoWeek: number) => ({
    amount: amt("float", amount),
    category_code: 0,
    category_hashable: true,
    date_parse: "ok",
    daily_rank: rank,
    monthly_rank: rank,
    monthly_code: rank,
    weekly_rank: rank,
    iso_year: isoYear,
    iso_week: isoWeek,
    date_code: rank,
  });
  const out = call("breakdown", {
    records: [rec("1.5", 1, 2026, 2), rec("2.5", 0, 2026, 1), rec("0.5", 1, 2026, 2)],
    category_present: false,
    category_code: -1,
    period_code: 1,
  });
  assert.equal(out.error_kind, null);
  assert.deepEqual(out.items, [
    { rep: 1, iso_year: 2026, iso_week: 1, value: { kind: "float", value: "2.5" } },
    { rep: 0, iso_year: 2026, iso_week: 2, value: { kind: "float", value: "2.0" } },
  ]);
  assert.deepEqual(out.total, { kind: "float", value: "4.5" });
});

test("daily: window, sequential round, unknown category appends", () => {
  const out = call("daily", {
    days: { kind: "ok", value: "2" },
    records: [
      { amount: amt("float", "0.125"), day_offset: 0, category_code: 0, enum_index: 0, category_hashable: true, date_hashable: true },
      { amount: amt("float", "0.125"), day_offset: 0, category_code: 0, enum_index: 0, category_hashable: true, date_hashable: true },
      { amount: amt("int", "3"), day_offset: 1, category_code: 9, enum_index: -1, category_hashable: true, date_hashable: true },
      { amount: amt("bad", ""), day_offset: -1, category_code: 0, enum_index: 0, category_hashable: true, date_hashable: true },
    ],
  });
  assert.equal(out.error_kind, null);
  assert.equal(out.days_echo, 2);
  // day0 cat0: round(0+0.125,2)=0.12 then round(0.12+0.125,2)=0.24 (0.245 float)
  assert.deepEqual(out.days[0].entries[0], {
    code: 0, enum_index: 0, rep_index: -1, value: { kind: "float", value: "0.24" },
  });
  assert.equal(out.days[1].entries.length, 6);
  assert.deepEqual(out.days[1].entries[5], {
    code: 9, enum_index: -1, rep_index: 2, value: { kind: "int", value: "3" },
  });
});

test("period: python tail slice semantics", () => {
  const rec = (amount: string, rank: number) => ({
    amount: amt("float", amount),
    category_code: 0,
    category_hashable: true,
    date_parse: "ok",
    daily_rank: rank,
    monthly_rank: rank,
    monthly_code: rank,
    weekly_rank: rank,
    iso_year: 2026,
    iso_week: rank + 1,
    date_code: rank,
  });
  const base = {
    records: [rec("1", 0), rec("2", 1), rec("4", 2)],
    period_code: 1,
  };
  const zero = call("period", { ...base, count: { kind: "ok", value: "0" } });
  assert.equal(zero.items.length, 3); // items[-0:] is everything
  const neg = call("period", { ...base, count: { kind: "ok", value: "-1" } });
  assert.equal(neg.items.length, 2); // items[1:]
  const bad = call("period", { ...base, count: { kind: "bad", value: "" } });
  assert.equal(bad.error_kind, "type");
});

test("budgets: remaining and pct, existence verdicts", () => {
  const out = call("budgets", {
    budgets: [
      { amount: amt("float", "100"), spent: amt("float", "25"), alert_count: 1 },
      { amount: amt("int", "0"), spent: amt("int", "5"), alert_count: 0 },
    ],
  });
  assert.equal(out.error_kind, null);
  assert.deepEqual(out.rows[0].remaining, { kind: "float", value: "75.0" });
  assert.deepEqual(out.rows[0].pct_used, { kind: "float", value: "25.0" });
  assert.deepEqual(out.rows[1].pct_used, { kind: "int", value: "0" });

  const dup = call("create_budget", {
    name_hashable: true, existing_codes: [0, 1], name_code: 1,
  });
  assert.equal(dup.verdict, "exists");
  const ok = call("create_budget", {
    name_hashable: true, existing_codes: [0, 1], name_code: 2,
  });
  assert.equal(ok.verdict, "create");
  const missing = call("add_alert", {
    name_hashable: true, existing_codes: [0], name_code: 3,
  });
  assert.equal(missing.verdict, "missing");
});

test("forecast prepare/finalize aggregation", () => {
  const prep = call("forecast_prepare", {
    records: [
      { amount: amt("float", "1.5"), date_code: 1, date_rank: 1, date_hashable: true },
      { amount: amt("int", "2"), date_code: 0, date_rank: 0, date_hashable: true },
      { amount: amt("float", "0.5"), date_code: 1, date_rank: 1, date_hashable: true },
    ],
  });
  assert.equal(prep.error_kind, null);
  assert.deepEqual(prep.values, [
    { kind: "int", value: "2" },
    { kind: "float", value: "2.0" },
  ]);
  const fin = call("forecast_finalize", {
    has_values: true,
    projected: [amt("float", "0.125"), amt("float", "1.005")],
    historical_avg: amt("float", "2.345"),
  });
  assert.deepEqual(fin.projected, [
    { kind: "float", value: "0.12" },
    { kind: "float", value: "1.0" },
  ]);
  assert.deepEqual(fin.avg_daily, { kind: "float", value: "2.35" });
});

test("space claim guard", () => {
  assert.throws(
    () => call("overview", { records: [], today_code: 0, space_id: "other" }),
    /space/i,
  );
});
