// Supplier compare judgement core tests
// (dual294 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  SupplierCompareCoreError,
  dispatchSupplierCompare,
} from "./supplier-compare-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchSupplierCompare({
    space_id: "sp",
    method,
    params,
  }) as Record<string, any>;
}

test("space and label gates", () => {
  assert.deepEqual(judge("space_gate", { space_blank: true }),
    { action: "raise", code: "space" });
  assert.deepEqual(judge("space_gate", { space_blank: false }),
    { action: "ok" });
  assert.equal(judge("record_labels",
    { sku_blank: false, supplier_blank: true }).code, "labels");
});

test("amount validation and Decimal normalisation", () => {
  assert.equal(judge("record_amount",
    { text: "1.2300", positive: true }).normalized, "1.2300");
  assert.equal(judge("record_amount",
    { text: " 1_000.00 ", positive: true }).normalized, "1000.00");
  assert.equal(judge("record_amount",
    { text: "1e6", positive: true }).normalized, "1E+6");
  assert.equal(judge("record_amount",
    { text: "nope", positive: true }).code, "invalid");
  assert.equal(judge("record_amount",
    { text: "0", positive: true }).code, "positive");
  assert.equal(judge("record_amount",
    { text: "-0", positive: false }).normalized, "-0");
  assert.equal(judge("record_amount",
    { text: "NaN", positive: false }).code, "decimal_invalid");
  assert.equal(judge("record_amount",
    { text: "Infinity", positive: true }).normalized, "Infinity");
});

test("record normalise floors and currency gate", () => {
  const verdict = judge("record_normalize", {
    moq_text: "0", lead_text: "-3",
    currency_blank: false, currency_upper: "EUR",
    supplier_len: 250,
  });
  assert.deepEqual(verdict, {
    action: "ok", moq: "1", lead_days: "0",
    currency: "EUR", supplier_keep: 200,
  });
  // currency-sweep 2026-12-26: truncation stored a
  // different currency than asked; junk now refuses.
  assert.equal(judge("record_normalize", {
    moq_text: "1", lead_text: "0",
    currency_blank: false, currency_upper: "EURX",
    supplier_len: 3,
  }).code, "currency_invalid");
  assert.equal(judge("record_normalize", {
    moq_text: "5", lead_text: "2",
    currency_blank: true, currency_upper: "",
    supplier_len: 3,
  }).currency, "USD");
});

test("merge overwrite selection and list ordering", () => {
  const rows = [
    { space_token: 0, sku_token: 0, supplier_token: 0 },
    { space_token: 0, sku_token: 0, supplier_token: 1 },
    { space_token: 1, sku_token: 0, supplier_token: 0 },
  ];
  assert.deepEqual(judge("record_merge", {
    rows, space_token: 0, sku_token: 0, supplier_token: 0,
  }).keep, [1, 2]);
  const listRows = [
    { space_token: 0, sku_token: 1, sku_rank: 1, supplier_rank: 0 },
    { space_token: 0, sku_token: 0, sku_rank: 0, supplier_rank: 1 },
    { space_token: 1, sku_token: 0, sku_rank: 0, supplier_rank: 0 },
  ];
  assert.deepEqual(judge("list", {
    rows: listRows, space_token: 0, sku_none: true, sku_token: 9,
  }).indices, [1, 0]);
});

function compareRow(over: Record<string, unknown>) {
  return {
    space_token: 0, sku_token: 0, sku_rank: 0, supplier_rank: 0,
    unit_text: "1", freight_text: "0", moq_text: "1",
    lead_text: "0", ...over,
  };
}

test("compare ranking, eligibility, quantise, best", () => {
  const verdict = judge("compare_rows", {
    qty_text: "10", space_token: 0, sku_token: 0,
    rows: [
      compareRow({ supplier_rank: 0, unit_text: "1.00005",
        moq_text: "100", lead_text: "1" }),
      compareRow({ supplier_rank: 1, unit_text: "2",
        freight_text: "0.5", moq_text: "10", lead_text: "9" }),
      compareRow({ supplier_rank: 2, unit_text: "2.5",
        lead_text: "2" }),
    ],
  });
  assert.deepEqual(verdict.rows.map((r: any) => r.index), [2, 1, 0]);
  assert.equal(verdict.best_position, 0);
  assert.equal(verdict.rows[2].landed_unit_cost, "1.0001");
  assert.equal(verdict.rows[2].total_cost, "10.00");
  assert.equal(verdict.rows[2].eligible, false);
});

test("compare qty gate and decimal invalid", () => {
  assert.equal(judge("compare_gate", { qty_text: "0" }).code, "qty");
  const verdict = judge("compare_rows", {
    qty_text: "1", space_token: 0, sku_token: 0,
    rows: [compareRow({ unit_text: "Infinity" })],
  });
  assert.equal(verdict.code, "decimal_invalid");
});

test("space claim mismatch and unknown method refused", () => {
  assert.throws(
    () => judge("list", {
      rows: [], space_token: 0, sku_none: true, sku_token: 0,
      supplier_compare_space_id: "other",
    }),
    SupplierCompareCoreError);
  assert.throws(() => judge("nope", {}), SupplierCompareCoreError);
});
