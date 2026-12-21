import assert from "node:assert/strict";
import test from "node:test";
import { dispatchLedgerJudgement } from "./ledger-judgement.ts";

function call(
  method: string,
  params: Record<string, unknown>,
  space = "global_legacy",
) {
  return dispatchLedgerJudgement({
    space_id: space,
    method,
    params,
  }) as Record<string, unknown>;
}

const fin = (value: number) => ({ kind: "finite", value });

test("parse: labeled beats bare, max wins, half-even cents", () => {
  const verdict = call("parse_invoice", {
    labeled: [fin(10.005), fin(35.5)],
    bare: [fin(999.99)],
    date: { year: 2026, month: 11, day: 17 },
    merchant_lines: [
      { has_date: false, has_amount: false },
      { has_date: true, has_amount: false },
    ],
    category_hits: [true, false, false, false, false, false],
  });
  assert.equal(verdict.amount_cents, "3550");
  assert.deepEqual(verdict.occurred_on, { year: 2026, month: 11, day: 17 });
  assert.equal(verdict.merchant_index, 0);
  assert.equal(verdict.merchant_max, 30);
  assert.equal(verdict.category_index, 0);
  // 2.675 * 100 = 267.5 exactly; Python round-half-even gives 268.
  const bare = call("parse_invoice", {
    labeled: [],
    bare: [fin(2.675)],
    date: null,
    merchant_lines: [],
    category_hits: [false, false, false, false, false, false],
  });
  assert.equal(bare.amount_cents, "268");
  assert.equal(bare.occurred_on, null);
  assert.equal(bare.merchant_index, -1);
  assert.equal(bare.category_index, -1);
  // Exact .5 ties go to even: 0.125*100=12.5 -> 12, 0.375*100=37.5 -> 38.
  const tie = (v: number) =>
    call("parse_invoice", {
      labeled: [fin(v)],
      bare: [],
      date: null,
      merchant_lines: [],
      category_hits: [],
    }).amount_cents;
  assert.equal(tie(0.125), "12");
  assert.equal(tie(0.375), "38");
});

test("parse: no amount, invalid date, merchant skip, overflow", () => {
  const verdict = call("parse_invoice", {
    labeled: [],
    bare: [],
    date: { year: 2026, month: 2, day: 30 },
    merchant_lines: [
      { has_date: true, has_amount: false },
      { has_date: false, has_amount: true },
      { has_date: false, has_amount: false },
    ],
    category_hits: [false, true, true, false, false, false],
  });
  assert.equal(verdict.amount_cents, null);
  assert.equal(verdict.occurred_on, null);
  assert.equal(verdict.merchant_index, 2);
  assert.equal(verdict.category_index, 1);
  const leap = call("parse_invoice", {
    labeled: [],
    bare: [],
    date: { year: 2028, month: 2, day: 29 },
    merchant_lines: [],
    category_hits: [],
  });
  assert.deepEqual(leap.occurred_on, { year: 2028, month: 2, day: 29 });
  const overflow = call("parse_invoice", {
    labeled: [{ kind: "inf" }],
    bare: [],
    date: null,
    merchant_lines: [],
    category_hits: [],
  });
  assert.equal(overflow.amount_overflow, true);
  assert.equal(overflow.amount_cents, null);
});

test("category: first hit wins, fallback -1", () => {
  assert.equal(
    call("guess_category", {
      category_hits: [false, false, true, true, false, false],
    }).category_index,
    2,
  );
  assert.equal(
    call("guess_category", { category_hits: [] }).category_index,
    -1,
  );
});

test("monthly summary: insertion order, totals, big ints", () => {
  const verdict = call("monthly_summary", {
    rows: [
      { category_code: 0, amount: { kind: "int", value: "100" } },
      { category_code: 1, amount: { kind: "int", value: "250" } },
      { category_code: 0, amount: { kind: "int", value: "9007199254740993" } },
    ],
  });
  assert.equal(verdict.count, 3);
  assert.deepEqual(verdict.total, {
    kind: "int",
    value: "9007199254741343",
  });
  assert.deepEqual(verdict.by_category, [
    { category_code: 0, amount: { kind: "int", value: "9007199254741093" } },
    { category_code: 1, amount: { kind: "int", value: "250" } },
  ]);
  const empty = call("monthly_summary", { rows: [] });
  assert.equal(empty.count, 0);
  assert.deepEqual(empty.total, { kind: "int", value: "0" });
  assert.deepEqual(empty.by_category, []);
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () => call("guess_category", { space_id: "sp-other" }),
    /space/,
  );
  assert.throws(() => call("nope", {}), /unknown ledger judgement method/);
  assert.throws(() => call("guess_category", {}, ""), /space_id is required/);
});
